from datetime import timedelta
from secrets import token_hex

from django.test import TestCase
from rest_framework.test import APIClient
from django.utils import timezone

from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.grupos.models import GrupoAsignacionORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM


def _fake_pwd():
    return token_hex(8)

URL = '/api/v1/dashboard/coordinador/'


class TestDashboardSinAuth(TestCase):

    def test_sin_token_devuelve_401(self):
        response = APIClient().get(URL)
        self.assertEqual(response.status_code, 401)


class TestDashboardCoordinador(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password=_fake_pwd(), rol='Coordinador', nivel_acceso=3, sede_id=1,
        )

        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=1,
        )

        self.estudiante = UsuarioORM.objects.create_user(
            username='est@ied.co', email='est@ied.co',
            password=_fake_pwd(), rol='Estudiante', nivel_acceso=1, sede_id=1,
        )

        ahora = timezone.now()

        GrupoAsignacionORM.objects.create(
            docente_id=self.docente.pk, estudiante_id=self.estudiante.pk,
            nombre_estudiante='Estudiante Test',
            confirmado_en=ahora, vigente_hasta=ahora + timedelta(days=15),
            activo=True, novedad_pendiente=False,
        )

        self.alerta_critica = AlertaORM.objects.create(
            modulo='MOD-01', estado='activa', nivel_riesgo='critico',
            descripcion='Alerta critica.',
            estudiante_id=self.estudiante.pk, docente_id=self.docente.pk,
        )
        self.alerta_alta = AlertaORM.objects.create(
            modulo='MOD-02', estado='activa', nivel_riesgo='alto',
            descripcion='Alerta alta.',
            estudiante_id=self.estudiante.pk, docente_id=self.docente.pk,
        )
        self.alerta_seguimiento = AlertaORM.objects.create(
            modulo='MOD-04', estado='en_seguimiento', nivel_riesgo='medio',
            descripcion='En seguimiento.',
            estudiante_id=self.estudiante.pk, docente_id=self.docente.pk,
        )
        self.alerta_cerrada = AlertaORM.objects.create(
            modulo='MOD-05', estado='cerrada', nivel_riesgo='medio',
            descripcion='Cerrada.',
            estudiante_id=self.estudiante.pk, docente_id=self.docente.pk,
        )

        LogAuditoriaORM.objects.create(
            actor_correo='system',
            evento='ALERTA_ESCALADA',
            detalle={'alerta_id': self.alerta_critica.pk, 'estudiante_id': self.estudiante.pk, 'nivel_riesgo': 'critico'},
        )
        LogAuditoriaORM.objects.create(
            actor_correo='system',
            evento='ALERTA_ESCALADA',
            detalle={'alerta_id': self.alerta_alta.pk, 'estudiante_id': self.estudiante.pk, 'nivel_riesgo': 'alto'},
        )

        VinculoPadreEstudianteORM.objects.create(
            padre_id=999, estudiante_id=self.estudiante.pk,
            vinculado_en=ahora - timedelta(days=30),
            activo=False, revocado_en=ahora - timedelta(days=1),
            razon_revocacion='Prueba de revocacion.',
        )

    def test_coordinador_recibe_200(self):
        self.client.force_authenticate(user=self.coordinador)
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)

    def test_estructura_respuesta(self):
        self.client.force_authenticate(user=self.coordinador)
        data = self.client.get(URL).json()

        self.assertIn('estadisticas', data)
        self.assertIn('alertas_por_modulo', data)
        self.assertIn('alertas_recientes', data)
        self.assertIn('casos_escalados', data)
        self.assertIn('pendientes_revision', data)
        self.assertIn('revocaciones_recientes', data)

    def test_estadisticas_correctas(self):
        self.client.force_authenticate(user=self.coordinador)
        data = self.client.get(URL).json()
        stats = data['estadisticas']

        self.assertEqual(stats['total_estudiantes'], 1)
        self.assertEqual(stats['alertas_activas'], 3)
        self.assertEqual(stats['criticas'], 1)
        self.assertEqual(stats['escaladas_recientes'], 2)

    def test_alertas_por_modulo(self):
        self.client.force_authenticate(user=self.coordinador)
        data = self.client.get(URL).json()

        self.assertEqual(data['alertas_por_modulo'].get('MOD-01'), 1)
        self.assertEqual(data['alertas_por_modulo'].get('MOD-02'), 1)
        self.assertEqual(data['alertas_por_modulo'].get('MOD-04'), 1)
        self.assertNotIn('MOD-05', data['alertas_por_modulo'])

    def test_alertas_recientes_incluye_campos(self):
        self.client.force_authenticate(user=self.coordinador)
        data = self.client.get(URL).json()

        for a in data['alertas_recientes']:
            self.assertIn('id', a)
            self.assertIn('estudiante_id', a)
            self.assertIn('nombre_estudiante', a)
            self.assertIn('modulo', a)
            self.assertIn('nivel_riesgo', a)
            self.assertIn('estado', a)
            self.assertIn('timestamp', a)

    def test_casos_escalados(self):
        self.client.force_authenticate(user=self.coordinador)
        data = self.client.get(URL).json()

        self.assertEqual(len(data['casos_escalados']), 2)

    def test_pendientes_revision(self):
        self.client.force_authenticate(user=self.coordinador)
        data = self.client.get(URL).json()

        self.assertEqual(len(data['pendientes_revision']), 3)

    def test_revocaciones_recientes(self):
        self.client.force_authenticate(user=self.coordinador)
        data = self.client.get(URL).json()

        self.assertEqual(len(data['revocaciones_recientes']), 1)
        r = data['revocaciones_recientes'][0]
        self.assertIn('padre_id', r)
        self.assertIn('razon', r)
        self.assertIn('revocado_en', r)

    def test_sede_aislamiento(self):
        coord_sede2 = UsuarioORM.objects.create_user(
            username='coord2@ied.co', email='coord2@ied.co',
            password=_fake_pwd(), rol='Coordinador', nivel_acceso=3, sede_id=2,
        )
        self.client.force_authenticate(user=coord_sede2)
        data = self.client.get(URL).json()

        self.assertEqual(data['estadisticas']['total_estudiantes'], 0)
        self.assertEqual(data['estadisticas']['alertas_activas'], 0)


class TestDashboardRoles(TestCase):

    def test_docente_recibe_403(self):
        docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=1,
        )
        client = APIClient()
        client.force_authenticate(user=docente)
        response = client.get(URL)
        self.assertEqual(response.status_code, 403)

    def test_padre_recibe_403(self):
        padre = UsuarioORM.objects.create_user(
            username='padre@mail.com', email='padre@mail.com',
            password=_fake_pwd(), rol='Padre', nivel_acceso=1, sede_id=1,
        )
        client = APIClient()
        client.force_authenticate(user=padre)
        response = client.get(URL)
        self.assertEqual(response.status_code, 403)

    def test_rector_recibe_200(self):
        rector = UsuarioORM.objects.create_user(
            username='rector@ied.co', email='rector@ied.co',
            password=_fake_pwd(), rol='Rector', nivel_acceso=4, sede_id=1,
        )
        client = APIClient()
        client.force_authenticate(user=rector)
        response = client.get(URL)
        self.assertEqual(response.status_code, 200)
