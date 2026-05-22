from django.test import TestCase
from rest_framework.test import APIClient
from datetime import timedelta
from secrets import token_hex

from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.grupos.models import GrupoAsignacionORM
from at360.adapters.db.datos.models import DatoAcademicoORM
from django.utils import timezone


def _fake_pwd():
    return token_hex(8)

URL = '/api/v1/estudiantes/'


class TestListadoSinAutenticacion(TestCase):

    def test_sin_token_devuelve_401(self):
        response = APIClient().get(URL)
        self.assertEqual(response.status_code, 401)


class TestListadoDocente(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self.otro_docente = UsuarioORM.objects.create_user(
            username='otro@ied.co', email='otro@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=1,
        )

        ahora = timezone.now()
        GrupoAsignacionORM.objects.create(
            docente_id=self.docente.pk, estudiante_id=1,
            nombre_estudiante='Estudiante Uno',
            confirmado_en=ahora, vigente_hasta=ahora + timedelta(days=15),
            activo=True, novedad_pendiente=False,
        )
        GrupoAsignacionORM.objects.create(
            docente_id=self.docente.pk, estudiante_id=2,
            nombre_estudiante='Estudiante Dos',
            confirmado_en=None, vigente_hasta=None,
            activo=True, novedad_pendiente=True,
        )
        GrupoAsignacionORM.objects.create(
            docente_id=self.otro_docente.pk, estudiante_id=3,
            nombre_estudiante='Estudiante Tres',
            confirmado_en=ahora, vigente_hasta=ahora + timedelta(days=15),
            activo=True, novedad_pendiente=False,
        )

        AlertaORM.objects.create(
            modulo='MOD-01', estado='activa', nivel_riesgo='alto',
            descripcion='Alerta activa.',
            estudiante_id=1, docente_id=self.docente.pk,
        )
        AlertaORM.objects.create(
            modulo='MOD-01', estado='cerrada', nivel_riesgo='medio',
            descripcion='Alerta cerrada.',
            estudiante_id=2, docente_id=self.docente.pk,
        )

        DatoAcademicoORM.objects.create(
            estudiante_id=2, nombre='Estudiante Dos',
            asignatura='Matematicas', nota=0.0,
            docente_id=self.docente.pk,
        )
        DatoAcademicoORM.objects.create(
            estudiante_id=1, nombre='Estudiante Uno',
            asignatura='Lenguaje', nota=4.5,
            docente_id=self.docente.pk,
        )

    def test_docente_ve_solo_sus_estudiantes(self):
        self.client.force_authenticate(user=self.docente)
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 2)
        ids = {e['estudiante_id'] for e in data}
        self.assertIn(1, ids)
        self.assertIn(2, ids)
        self.assertNotIn(3, ids)

    def test_docente_verifica_campos_respuesta(self):
        self.client.force_authenticate(user=self.docente)
        response = self.client.get(URL)
        data = response.json()
        for e in data:
            self.assertIn('estudiante_id', e)
            self.assertIn('nombre', e)
            self.assertIn('codigo', e)
            self.assertIn('semaforo', e)
            self.assertIn('docente_actual', e)
            self.assertIn('alertas_activas', e)
            self.assertIn('riesgo_academico', e)
            self.assertIn('novedad_pendiente', e)

    def test_semaforo_calculo_correcto(self):
        self.client.force_authenticate(user=self.docente)
        response = self.client.get(URL)
        data = {e['estudiante_id']: e for e in response.json()}
        self.assertEqual(data[1]['semaforo'], 'verde')
        self.assertEqual(data[2]['semaforo'], 'amarillo')

    def test_alertas_activas_conteo(self):
        self.client.force_authenticate(user=self.docente)
        data = {e['estudiante_id']: e for e in self.client.get(URL).json()}
        self.assertEqual(data[1]['alertas_activas'], 1)
        self.assertEqual(data[2]['alertas_activas'], 0)

    def test_riesgo_academico(self):
        self.client.force_authenticate(user=self.docente)
        data = {e['estudiante_id']: e for e in self.client.get(URL).json()}
        self.assertFalse(data[1]['riesgo_academico'])
        self.assertTrue(data[2]['riesgo_academico'])


class TestListadoCoordinador(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password=_fake_pwd(), rol='Coordinador', nivel_acceso=3, sede_id=1,
        )
        self.docente_a = UsuarioORM.objects.create_user(
            username='doc_a@ied.co', email='doc_a@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self.docente_b = UsuarioORM.objects.create_user(
            username='doc_b@ied.co', email='doc_b@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=2,
        )

        # Estudiantes con el rol adecuado
        self.estudiante_sede1 = UsuarioORM.objects.create_user(
            username='est1@ied.co', email='est1@ied.co',
            password=_fake_pwd(), rol='Estudiante', nivel_acceso=1, sede_id=1,
        )
        self.estudiante_sede2 = UsuarioORM.objects.create_user(
            username='est2@ied.co', email='est2@ied.co',
            password=_fake_pwd(), rol='Estudiante', nivel_acceso=1, sede_id=2,
        )

        ahora = timezone.now()
        GrupoAsignacionORM.objects.create(
            docente_id=self.docente_a.pk, estudiante_id=self.estudiante_sede1.pk,
            nombre_estudiante='Sede1 Estudiante',
            confirmado_en=ahora, vigente_hasta=ahora + timedelta(days=15),
            activo=True, novedad_pendiente=False,
        )
        GrupoAsignacionORM.objects.create(
            docente_id=self.docente_b.pk, estudiante_id=self.estudiante_sede2.pk,
            nombre_estudiante='Sede2 Estudiante',
            confirmado_en=ahora, vigente_hasta=ahora + timedelta(days=15),
            activo=True, novedad_pendiente=False,
        )

    def test_coordinador_ve_estudiantes_de_su_sede(self):
        self.client.force_authenticate(user=self.coordinador)
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        ids = {e['estudiante_id'] for e in data}
        self.assertIn(self.estudiante_sede1.pk, ids)
        self.assertNotIn(self.estudiante_sede2.pk, ids)

    def test_coordinador_lista_vacia_sin_estudiantes(self):
        coord_sede_vacia = UsuarioORM.objects.create_user(
            username='coord2@ied.co', email='coord2@ied.co',
            password=_fake_pwd(), rol='Coordinador', nivel_acceso=3, sede_id=99,
        )
        self.client.force_authenticate(user=coord_sede_vacia)
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])


class TestListadoSinPermiso(TestCase):

    def test_padre_recibe_403(self):
        padre = UsuarioORM.objects.create_user(
            username='padre@mail.com', email='padre@mail.com',
            password=_fake_pwd(), rol='Padre', nivel_acceso=1, sede_id=1,
        )
        client = APIClient()
        client.force_authenticate(user=padre)
        response = client.get(URL)
        self.assertEqual(response.status_code, 403)
