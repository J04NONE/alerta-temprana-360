from datetime import timedelta
from secrets import token_hex

from django.test import TestCase
from rest_framework.test import APIClient
from django.utils import timezone

from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.grupos.models import GrupoAsignacionORM


def _fake_pwd():
    return token_hex(8)

URL = '/api/v1/dashboard/docente/'


class TestDocenteDashboardSinAuth(TestCase):

    def test_sin_token_devuelve_401(self):
        response = APIClient().get(URL)
        self.assertEqual(response.status_code, 401)


class TestDocenteDashboard(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=1,
        )

        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password=_fake_pwd(), rol='Coordinador', nivel_acceso=3, sede_id=1,
        )

        self.estudiante1 = UsuarioORM.objects.create_user(
            username='est1@ied.co', email='est1@ied.co',
            password=_fake_pwd(), rol='Estudiante', nivel_acceso=1, sede_id=1,
        )

        self.estudiante2 = UsuarioORM.objects.create_user(
            username='est2@ied.co', email='est2@ied.co',
            password=_fake_pwd(), rol='Estudiante', nivel_acceso=1, sede_id=1,
        )

        self.otro_docente = UsuarioORM.objects.create_user(
            username='doc2@ied.co', email='doc2@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=1,
        )

        ahora = timezone.now()

        # Asignaciones para el docente
        GrupoAsignacionORM.objects.create(
            docente_id=self.docente.pk, estudiante_id=self.estudiante1.pk,
            nombre_estudiante='Estudiante Test',
            confirmado_en=ahora, vigente_hasta=ahora + timedelta(days=15),
            activo=True, novedad_pendiente=False,
        )
        GrupoAsignacionORM.objects.create(
            docente_id=self.docente.pk, estudiante_id=self.estudiante2.pk,
            nombre_estudiante='Estudiante Test 2',
            confirmado_en=None, vigente_hasta=ahora - timedelta(days=5),
            activo=True, novedad_pendiente=False,
        )

        # Alerta activa critica (del docente)
        self.alerta_critica = AlertaORM.objects.create(
            modulo='MOD-01', estado='activa', nivel_riesgo='critico',
            descripcion='Alerta critica.',
            estudiante_id=self.estudiante1.pk, docente_id=self.docente.pk,
        )
        # Alerta activa alta
        self.alerta_alta = AlertaORM.objects.create(
            modulo='MOD-02', estado='activa', nivel_riesgo='alto',
            descripcion='Alerta alta.',
            estudiante_id=self.estudiante1.pk, docente_id=self.docente.pk,
        )
        # Alerta en seguimiento medio
        self.alerta_seguimiento = AlertaORM.objects.create(
            modulo='MOD-04', estado='en_seguimiento', nivel_riesgo='medio',
            descripcion='En seguimiento.',
            estudiante_id=self.estudiante1.pk, docente_id=self.docente.pk,
        )
        # Alerta cerrada (no deberia contar como activa)
        AlertaORM.objects.create(
            modulo='MOD-05', estado='cerrada', nivel_riesgo='medio',
            descripcion='Cerrada.',
            estudiante_id=self.estudiante1.pk, docente_id=self.docente.pk,
        )
        # Alerta de otro docente (no debe aparecer)
        AlertaORM.objects.create(
            modulo='MOD-03', estado='activa', nivel_riesgo='critico',
            descripcion='Alerta de otro docente.',
            estudiante_id=self.estudiante1.pk, docente_id=self.otro_docente.pk,
        )

    def test_docente_recibe_200(self):
        self.client.force_authenticate(user=self.docente)
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)

    def test_estructura_respuesta(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(URL).json()

        self.assertIn('estadisticas', data)
        self.assertIn('semaforo', data)
        self.assertIn('alertas_recientes', data)
        self.assertIn('alertas_criticas', data)

    def test_estadisticas_correctas(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(URL).json()
        stats = data['estadisticas']

        self.assertEqual(stats['total_estudiantes'], 2)
        self.assertEqual(stats['alertas_activas'], 3)
        self.assertEqual(stats['criticas'], 1)

    def test_semaforo_presente(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(URL).json()
        sem = data['semaforo']

        self.assertIn('verde', sem)
        self.assertIn('amarillo', sem)
        self.assertIn('rojo', sem)
        self.assertGreaterEqual(sum(sem.values()), 0)

    def test_alertas_recientes_incluye_campos(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(URL).json()

        for a in data['alertas_recientes']:
            self.assertIn('id', a)
            self.assertIn('estudiante_id', a)
            self.assertIn('nombre_estudiante', a)
            self.assertIn('modulo', a)
            self.assertIn('nivel_riesgo', a)
            self.assertIn('estado', a)
            self.assertIn('timestamp', a)

    def test_alertas_criticas_solo_criticas(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(URL).json()

        for a in data['alertas_criticas']:
            self.assertEqual(a['nivel_riesgo'], 'critico')

    def test_no_incluye_alertas_de_otro_docente(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(URL).json()

        ids = [a['id'] for a in data['alertas_recientes']]
        self.assertNotIn(AlertaORM.objects.get(
            docente_id=self.otro_docente.pk
        ).pk, ids)

    def test_roles_no_docente_reciben_403(self):
        self.client.force_authenticate(user=self.coordinador)
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 403)

    def test_sin_asignaciones_devuelve_ceros(self):
        docente_sin = UsuarioORM.objects.create_user(
            username='doc3@ied.co', email='doc3@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self.client.force_authenticate(user=docente_sin)
        data = self.client.get(URL).json()

        self.assertEqual(data['estadisticas']['total_estudiantes'], 0)
        self.assertEqual(data['estadisticas']['alertas_activas'], 0)
        self.assertEqual(data['estadisticas']['criticas'], 0)
