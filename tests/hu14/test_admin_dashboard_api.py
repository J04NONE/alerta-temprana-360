from datetime import timedelta
from secrets import token_hex

from django.test import TestCase
from rest_framework.test import APIClient
from django.utils import timezone

from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM
from at360.adapters.db.datos.models import ImportacionLogORM


def _fake_pwd():
    return token_hex(8)

URL = '/api/v1/dashboard/admin/'


class TestAdminDashboardSinAuth(TestCase):

    def test_sin_token_devuelve_401(self):
        response = APIClient().get(URL)
        self.assertEqual(response.status_code, 401)


class TestAdminDashboard(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.admin = UsuarioORM.objects.create_user(
            username='admin@ied.co', email='admin@ied.co',
            password=_fake_pwd(), rol='AdminTI', nivel_acceso=5, sede_id=1,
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

        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password=_fake_pwd(), rol='Coordinador', nivel_acceso=3, sede_id=1,
        )

        ahora = timezone.now()

        self.alerta_activa = AlertaORM.objects.create(
            modulo='MOD-01', estado='activa', nivel_riesgo='critico',
            descripcion='Alerta activa.',
            estudiante_id=self.estudiante.pk, docente_id=self.docente.pk,
        )
        self.alerta_cerrada = AlertaORM.objects.create(
            modulo='MOD-05', estado='cerrada', nivel_riesgo='medio',
            descripcion='Cerrada.',
            estudiante_id=self.estudiante.pk, docente_id=self.docente.pk,
        )

        for evento in ['DOCENTE_CREADO', 'ALERTA_ESCALADA', 'PADRE_VINCULADO']:
            LogAuditoriaORM.objects.create(
                actor_correo=self.admin.email,
                evento=evento,
                detalle={'info': 'test'},
                timestamp=ahora - timedelta(hours=1),
            )

        VinculoPadreEstudianteORM.objects.create(
            padre_id=999, estudiante_id=self.estudiante.pk,
            vinculado_en=ahora - timedelta(days=30),
            activo=False, revocado_en=ahora - timedelta(days=1),
            razon_revocacion='Revocacion de prueba.',
        )

        ImportacionLogORM.objects.create(
            tipo='carga_masiva', archivo='data.csv',
            actor_id=self.admin.pk,
            resultado={'registros': 100, 'alertas_generadas': 2, 'exito': True},
            estado='exitoso',
        )
        ImportacionLogORM.objects.create(
            tipo='delta_csv', archivo='delta.csv',
            actor_id=self.admin.pk,
            resultado={'registros': 25, 'exito': True},
            estado='exitoso',
        )

        self.client.force_authenticate(user=self.admin)

    def test_admin_recibe_200(self):
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)

    def test_estructura_respuesta(self):
        data = self.client.get(URL).json()

        self.assertIn('totales_globales', data)
        self.assertIn('usuarios_por_sede', data)
        self.assertIn('logs_auditoria', data)
        self.assertIn('estado_sistema', data)
        self.assertIn('revocaciones_recientes', data)

    def test_totales_globales_correctos(self):
        data = self.client.get(URL).json()
        tg = data['totales_globales']

        self.assertEqual(tg['total_usuarios'], 5)
        self.assertIn('AdminTI', tg['por_rol'])
        self.assertIn('Docente', tg['por_rol'])
        self.assertIn('Estudiante', tg['por_rol'])
        self.assertIn('Coordinador', tg['por_rol'])
        self.assertEqual(tg['alertas_total'], 2)
        self.assertIn('activa', tg['alertas_por_estado'])
        self.assertIn('cerrada', tg['alertas_por_estado'])

    def test_usuarios_por_sede_incluye_ambas_sedes(self):
        data = self.client.get(URL).json()
        sedes = data['usuarios_por_sede']

        sede_ids = {s['sede_id'] for s in sedes}
        self.assertIn(1, sede_ids)
        self.assertIn(2, sede_ids)

    def test_logs_auditoria_incluye_eventos(self):
        data = self.client.get(URL).json()
        logs = data['logs_auditoria']

        eventos = {l['evento'] for l in logs}
        self.assertIn('DOCENTE_CREADO', eventos)
        self.assertIn('ALERTA_ESCALADA', eventos)
        self.assertIn('PADRE_VINCULADO', eventos)
        self.assertLessEqual(len(logs), 50)

    def test_estado_sistema_tiene_campos(self):
        data = self.client.get(URL).json()
        es = data['estado_sistema']

        self.assertIn('alertas_activas_global', es)
        self.assertIn('escalamientos_ultimas_24h', es)
        self.assertIn('ultimo_escalamiento', es)
        self.assertIn('total_importaciones_carga_masiva', es)
        self.assertIn('total_importaciones_delta', es)

    def test_estado_sistema_metricas_correctas(self):
        data = self.client.get(URL).json()
        es = data['estado_sistema']

        self.assertEqual(es['alertas_activas_global'], 1)
        self.assertEqual(es['escalamientos_ultimas_24h'], 1)
        self.assertEqual(es['total_importaciones_carga_masiva'], 1)
        self.assertEqual(es['total_importaciones_delta'], 1)

    def test_revocaciones_recientes(self):
        data = self.client.get(URL).json()
        revs = data['revocaciones_recientes']

        self.assertEqual(len(revs), 1)
        self.assertIn('padre_id', revs[0])
        self.assertIn('estudiante_id', revs[0])
        self.assertIn('razon', revs[0])
        self.assertIn('revocado_en', revs[0])

    def test_alcance_global_incluye_sede2(self):
        data = self.client.get(URL).json()
        self.assertEqual(data['totales_globales']['total_usuarios'], 5)

    def test_sin_datos_devuelve_estructura_vacia(self):
        admin_vacio = UsuarioORM.objects.create_user(
            username='admin2@ied.co', email='admin2@ied.co',
            password=_fake_pwd(), rol='AdminTI', nivel_acceso=5, sede_id=999,
        )
        client = APIClient()
        client.force_authenticate(user=admin_vacio)
        data = client.get(URL).json()

        self.assertEqual(data['totales_globales']['total_usuarios'], 6)
        self.assertIn('usuarios_por_sede', data)
        self.assertIn('logs_auditoria', data)
        self.assertIn('estado_sistema', data)


class TestAdminDashboardRoles(TestCase):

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

    def test_rector_recibe_403(self):
        rector = UsuarioORM.objects.create_user(
            username='rector@ied.co', email='rector@ied.co',
            password=_fake_pwd(), rol='Rector', nivel_acceso=4, sede_id=1,
        )
        client = APIClient()
        client.force_authenticate(user=rector)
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
