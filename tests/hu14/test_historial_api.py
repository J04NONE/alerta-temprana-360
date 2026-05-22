"""
Tests de aceptación HU-14 — Consultar el Historial 360 de un Estudiante
Cubren los tres escenarios Gherkin de Taiga: Coordinador, PDF (parcial) y Padre.
"""

from django.test import TestCase
from rest_framework.test import APIClient

from datetime import timedelta

from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.seguimientos.models import SeguimientoORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM
from at360.adapters.db.grupos.models import GrupoAsignacionORM
from django.utils import timezone


ESTUDIANTE_ID = 77
URL = f'/api/v1/estudiantes/{ESTUDIANTE_ID}/historial/'


class TestHU14HistorialCoordinador(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password='Coord1234!', rol='Coordinador', nivel_acceso=3, sede_id=1,
        )
        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password='Doc1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )

        self.alerta_activa = AlertaORM.objects.create(
            modulo='MOD-01', estado='activa', nivel_riesgo='alto',
            descripcion='Descripción detallada del incidente.',
            estudiante_id=ESTUDIANTE_ID, docente_id=self.docente.pk,
        )
        self.alerta_cerrada = AlertaORM.objects.create(
            modulo='MOD-04', estado='cerrada', nivel_riesgo='medio',
            descripcion='Caso cerrado exitosamente.',
            estudiante_id=ESTUDIANTE_ID, docente_id=self.docente.pk,
        )
        SeguimientoORM.objects.create(
            alerta_id=self.alerta_activa.pk, actor_id=self.coordinador.pk,
            tipo_intervencion='reunion', observaciones='Se realizó reunión con padres.',
        )

    def test_coordinador_ve_todas_las_alertas_y_seguimientos(self):
        """
        Dado que el Coordinador selecciona un estudiante
        Cuando GET /api/v1/estudiantes/{id}/historial/
        Entonces ve todas las alertas (activas y cerradas) con seguimientos.
        """
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['estudiante_id'], ESTUDIANTE_ID)
        self.assertEqual(len(data['alertas']), 2)

        alerta_con_seg = next(a for a in data['alertas'] if a['id'] == self.alerta_activa.pk)
        self.assertIn('descripcion', alerta_con_seg)
        self.assertIn('docente_id', alerta_con_seg)
        self.assertEqual(len(alerta_con_seg['seguimientos']), 1)
        self.assertEqual(alerta_con_seg['seguimientos'][0]['tipo_intervencion'], 'reunion')

    def test_coordinador_genera_registro_en_audit_log(self):
        """
        Cada consulta del Coordinador debe quedar en el log de auditoría.
        """
        self.client.force_authenticate(user=self.coordinador)
        logs_antes = LogAuditoriaORM.objects.count()

        self.client.get(URL)

        self.assertEqual(LogAuditoriaORM.objects.count(), logs_antes + 1)
        log = LogAuditoriaORM.objects.filter(evento='HISTORIAL_CONSULTADO').latest('timestamp')
        self.assertEqual(log.actor_correo, 'coord@ied.co')
        self.assertEqual(log.detalle['estudiante_id'], ESTUDIANTE_ID)
        self.assertEqual(log.detalle['rol_actor'], 'Coordinador')

    def test_sin_autenticacion_devuelve_401(self):
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 401)


class TestHU14HistorialDocente(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password='Doc1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self.otro_docente = UsuarioORM.objects.create_user(
            username='otro@ied.co', email='otro@ied.co',
            password='Otro1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )

        # Grupo vigente para que self.docente tenga semáforo verde (T-03.2)
        ahora = timezone.now()
        GrupoAsignacionORM.objects.create(
            docente_id=self.docente.pk, estudiante_id=ESTUDIANTE_ID,
            nombre_estudiante='Test',
            confirmado_en=ahora, vigente_hasta=ahora + timedelta(days=15),
            activo=True, novedad_pendiente=False,
        )

        self.alerta_propia = AlertaORM.objects.create(
            modulo='MOD-02', estado='activa', nivel_riesgo='medio',
            descripcion='Accidente en educación física.',
            estudiante_id=ESTUDIANTE_ID, docente_id=self.docente.pk,
        )
        AlertaORM.objects.create(
            modulo='MOD-06', estado='en_seguimiento', nivel_riesgo='medio',
            descripcion='Dificultad lectora.',
            estudiante_id=ESTUDIANTE_ID, docente_id=self.otro_docente.pk,
        )

    def test_docente_solo_ve_sus_propias_alertas(self):
        """
        Un Docente sólo debe ver las alertas del estudiante que él mismo registró.
        """
        self.client.force_authenticate(user=self.docente)

        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        alertas = response.json()['alertas']
        self.assertEqual(len(alertas), 1)
        self.assertEqual(alertas[0]['id'], self.alerta_propia.pk)

    def test_docente_ve_descripcion_y_seguimientos(self):
        """
        Con semáforo verde (confirmación vigente), ve detalles completos.
        """
        self.client.force_authenticate(user=self.docente)
        response = self.client.get(URL)
        alerta = response.json()['alertas'][0]
        self.assertIn('descripcion', alerta)
        self.assertIn('seguimientos', alerta)

    def test_docente_sin_confirmacion_no_ve_descripcion_ni_seguimientos(self):
        """
        T-03.2: Con semáforo rojo (sin confirmación vigente), solo ve datos básicos.
        """
        docente_sin_grupo = UsuarioORM.objects.create_user(
            username='doc2@ied.co', email='doc2@ied.co',
            password='Doc1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        AlertaORM.objects.create(
            modulo='MOD-05', estado='activa', nivel_riesgo='medio',
            descripcion='Descripcion sensible que NO debe ver sin confirmar.',
            estudiante_id=ESTUDIANTE_ID, docente_id=docente_sin_grupo.pk,
        )
        self.client.force_authenticate(user=docente_sin_grupo)

        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        alerta = response.json()['alertas'][0]
        self.assertNotIn('descripcion', alerta)
        self.assertNotIn('seguimientos', alerta)
        self.assertNotIn('docente_id', alerta)
        # Datos básicos visibles
        self.assertIn('modulo', alerta)
        self.assertIn('estado', alerta)
        self.assertIn('nivel_riesgo', alerta)


class TestHU14HistorialPadre(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.padre = UsuarioORM.objects.create_user(
            username='padre@gmail.com', email='padre@gmail.com',
            password='Padre1234!', rol='Padre', nivel_acceso=1, sede_id=1,
        )
        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password='Doc1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )

        VinculoPadreEstudianteORM.objects.create(
            padre_id=self.padre.pk,
            estudiante_id=ESTUDIANTE_ID,
            vinculado_en=timezone.now(),
            activo=True,
        )

        AlertaORM.objects.create(
            modulo='MOD-03', estado='activa', nivel_riesgo='critico',
            descripcion='Descripción sensible que el padre NO debe ver.',
            estudiante_id=ESTUDIANTE_ID, docente_id=self.docente.pk,
        )
        AlertaORM.objects.create(
            modulo='MOD-01', estado='cerrada', nivel_riesgo='alto',
            descripcion='Caso cerrado.',
            estudiante_id=ESTUDIANTE_ID, docente_id=self.docente.pk,
        )

    def test_padre_no_ve_alertas_cerradas(self):
        """
        El Padre sólo ve alertas abiertas, no las cerradas.
        """
        self.client.force_authenticate(user=self.padre)

        response = self.client.get(URL)

        self.assertEqual(response.status_code, 200)
        alertas = response.json()['alertas']
        self.assertEqual(len(alertas), 1)
        self.assertEqual(alertas[0]['estado'], 'activa')

    def test_padre_no_recibe_descripcion_ni_seguimientos(self):
        """
        La vista restringida del Padre NO incluye descripción ni seguimientos.
        """
        self.client.force_authenticate(user=self.padre)

        response = self.client.get(URL)

        alerta = response.json()['alertas'][0]
        self.assertNotIn('descripcion', alerta)
        self.assertNotIn('seguimientos', alerta)
        self.assertNotIn('docente_id', alerta)

    def test_padre_sin_vinculo_activo_recibe_403(self):
        """
        Un Padre sin vínculo activo con el estudiante recibe HTTP 403.
        """
        otro_padre = UsuarioORM.objects.create_user(
            username='otro@gmail.com', email='otro@gmail.com',
            password='Otro1234!', rol='Padre', nivel_acceso=1, sede_id=1,
        )
        self.client.force_authenticate(user=otro_padre)

        response = self.client.get(URL)

        self.assertEqual(response.status_code, 403)

    def test_padre_con_vinculo_inactivo_recibe_403(self):
        """
        Un vínculo revocado (activo=False) no otorga acceso.
        """
        VinculoPadreEstudianteORM.objects.filter(
            padre_id=self.padre.pk, estudiante_id=ESTUDIANTE_ID
        ).update(activo=False)
        self.client.force_authenticate(user=self.padre)

        response = self.client.get(URL)

        self.assertEqual(response.status_code, 403)
