from datetime import timedelta
from secrets import token_hex

from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from django.utils import timezone

from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.grupos.models import GrupoAsignacionORM
from at360.adapters.db.datos.models import DatoAcademicoORM, ImportacionLogORM


def _fake_pwd():
    return token_hex(8)

URL = '/api/v1/dashboard/rector/'


class TestRectorDashboardSinAuth(TestCase):

    def test_sin_token_devuelve_401(self):
        response = APIClient().get(URL)
        self.assertEqual(response.status_code, 401)


class TestRectorDashboard(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.rector = UsuarioORM.objects.create_user(
            username='rector@ied.co', email='rector@ied.co',
            password=_fake_pwd(), rol='Rector', nivel_acceso=4, sede_id=1,
        )

        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=1,
        )

        self.estudiante = UsuarioORM.objects.create_user(
            username='est@ied.co', email='est@ied.co',
            password=_fake_pwd(), rol='Estudiante', nivel_acceso=1, sede_id=1,
        )

        self.estudiante_sede2 = UsuarioORM.objects.create_user(
            username='est2@ied.co', email='est2@ied.co',
            password=_fake_pwd(), rol='Estudiante', nivel_acceso=1, sede_id=2,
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
            timestamp=ahora - timedelta(hours=30),
        )

        DatoAcademicoORM.objects.create(
            estudiante_id=self.estudiante.pk, nombre='Test',
            asignatura='Matematicas', nota=0.0,
            num_matriculas=1, docente_id=self.docente.pk,
        )
        DatoAcademicoORM.objects.create(
            estudiante_id=self.estudiante.pk, nombre='Test',
            asignatura='Lenguaje', nota=3.5,
            num_matriculas=4, docente_id=self.docente.pk,
        )

        ImportacionLogORM.objects.create(
            tipo='carga_masiva', archivo='estudiantes.csv',
            actor_id=self.rector.pk,
            resultado={'registros': 150, 'alertas_generadas': 3, 'exito': True},
            estado='exitoso',
        )
        ImportacionLogORM.objects.create(
            tipo='carga_masiva', archivo='notas.csv',
            actor_id=self.rector.pk,
            resultado={'registros': 200, 'alertas_generadas': 0, 'exito': True},
            estado='exitoso',
        )

        self.client.force_authenticate(user=self.rector)

    def test_rector_recibe_200(self):
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)

    def test_estructura_respuesta(self):
        data = self.client.get(URL).json()

        self.assertIn('estadisticas_globales', data)
        self.assertIn('riesgo_academico', data)
        self.assertIn('alertas_escaladas', data)
        self.assertIn('carga_masiva_reciente', data)
        self.assertIn('alertas_por_modulo', data)

    def test_estadisticas_globales_correctas(self):
        data = self.client.get(URL).json()
        stats = data['estadisticas_globales']

        self.assertEqual(stats['total_alertas'], 4)
        self.assertEqual(stats['activas'], 2)
        self.assertEqual(stats['en_seguimiento'], 1)
        self.assertEqual(stats['remitidas'], 0)
        self.assertEqual(stats['validadas'], 0)
        self.assertEqual(stats['cerradas'], 1)
        self.assertAlmostEqual(stats['tasa_cierre'], 25.0)

    def test_riesgo_academico(self):
        data = self.client.get(URL).json()
        ra = data['riesgo_academico']

        self.assertEqual(ra['total_estudiantes_con_indicador'], 1)
        self.assertEqual(ra['por_indicador']['nota_cero'], 1)
        self.assertEqual(ra['por_indicador']['tres_o_mas_matriculas'], 1)

    def test_alertas_escaladas(self):
        data = self.client.get(URL).json()
        escaladas = data['alertas_escaladas']

        self.assertEqual(len(escaladas), 1)
        self.assertEqual(escaladas[0]['alerta_id'], self.alerta_critica.pk)
        self.assertEqual(escaladas[0]['nivel_riesgo'], 'critico')
        self.assertIn('horas_sin_atencion', escaladas[0])

    def test_carga_masiva_reciente(self):
        data = self.client.get(URL).json()
        cm = data['carga_masiva_reciente']

        self.assertEqual(cm['total_importaciones'], 2)
        self.assertIsNotNone(cm['ultima_importacion'])
        self.assertEqual(cm['ultimo_registros'], 200)
        self.assertEqual(cm['ultimo_alertas_generadas'], 0)

    def test_alertas_por_modulo(self):
        data = self.client.get(URL).json()
        apm = data['alertas_por_modulo']

        self.assertIn('MOD-01', apm)
        self.assertIn('MOD-02', apm)
        self.assertIn('MOD-04', apm)
        self.assertEqual(apm['MOD-01']['critico'], 1)
        self.assertEqual(apm['MOD-01']['total'], 1)
        self.assertEqual(apm['MOD-02']['alto'], 1)
        self.assertEqual(apm['MOD-02']['total'], 1)
        self.assertEqual(apm['MOD-04']['medio'], 1)
        self.assertEqual(apm['MOD-04']['total'], 1)
        self.assertEqual(apm['MOD-03']['total'], 0)

    def test_sede_aislamiento(self):
        rector_sede2 = UsuarioORM.objects.create_user(
            username='rector2@ied.co', email='rector2@ied.co',
            password=_fake_pwd(), rol='Rector', nivel_acceso=4, sede_id=2,
        )
        self.client.force_authenticate(user=rector_sede2)
        data = self.client.get(URL).json()

        self.assertEqual(data['estadisticas_globales']['total_alertas'], 0)
        self.assertEqual(data['riesgo_academico']['total_estudiantes_con_indicador'], 0)
        self.assertEqual(len(data['alertas_escaladas']), 0)

    def test_sin_datos_devuelve_estructura_vacia(self):
        rector_sin_sede = UsuarioORM.objects.create_user(
            username='rector3@ied.co', email='rector3@ied.co',
            password=_fake_pwd(), rol='Rector', nivel_acceso=4, sede_id=999,
        )
        self.client.force_authenticate(user=rector_sin_sede)
        data = self.client.get(URL).json()

        self.assertEqual(data['estadisticas_globales']['total_alertas'], 0)
        self.assertEqual(len(data['alertas_escaladas']), 0)
        self.assertIsNone(data['carga_masiva_reciente']['ultima_importacion'])


class TestRectorDashboardRoles(TestCase):

    def test_docente_recibe_403(self):
        docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=1,
        )
        client = APIClient()
        client.force_authenticate(user=docente)
        response = client.get(URL)
        self.assertEqual(response.status_code, 403)

    def test_coordinador_recibe_403(self):
        coord = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password=_fake_pwd(), rol='Coordinador', nivel_acceso=3, sede_id=1,
        )
        client = APIClient()
        client.force_authenticate(user=coord)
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
