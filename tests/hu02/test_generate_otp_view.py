from django.test import TestCase, override_settings
from django.test.client import Client

from at360.adapters.db.usuarios.models import UsuarioORM


@override_settings(STORAGES={'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class TestGenerateOTPViewRoles(TestCase):

    def setUp(self):
        self.client = Client()
        pwd = 'Pass1234!'

        self.admin = UsuarioORM.objects.create_user(
            username='admin@ied.co', email='admin@ied.co',
            password=pwd, rol='AdminTI', nivel_acceso=5, sede_id=1,
        )
        self.rector = UsuarioORM.objects.create_user(
            username='rector@ied.co', email='rector@ied.co',
            password=pwd, rol='Rector', nivel_acceso=4, sede_id=1,
        )
        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password=pwd, rol='Coordinador', nivel_acceso=3, sede_id=1,
        )
        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password=pwd, rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self.pwd = pwd

    def test_sin_auth_redirige(self):
        response = self.client.get('/admin/generar-otp/')
        self.assertIn(response.status_code, (302, 401))

    def test_admin_accede_200(self):
        self.client.login(username='admin@ied.co', password=self.pwd)
        response = self.client.get('/admin/generar-otp/')
        self.assertEqual(response.status_code, 200)

    def test_rector_accede_200(self):
        self.client.login(username='rector@ied.co', password=self.pwd)
        response = self.client.get('/admin/generar-otp/')
        self.assertEqual(response.status_code, 200)

    def test_coordinador_accede_200(self):
        self.client.login(username='coord@ied.co', password=self.pwd)
        response = self.client.get('/admin/generar-otp/')
        self.assertEqual(response.status_code, 200)

    def test_docente_no_accede(self):
        self.client.login(username='doc@ied.co', password=self.pwd)
        response = self.client.get('/admin/generar-otp/')
        self.assertEqual(response.status_code, 302)


@override_settings(STORAGES={'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class TestGenerateOTPViewContexto(TestCase):

    def setUp(self):
        self.client = Client()
        pwd = 'Pass1234!'
        self.admin = UsuarioORM.objects.create_user(
            username='admin2@ied.co', email='admin2@ied.co',
            password=pwd, rol='AdminTI', nivel_acceso=5, sede_id=1,
        )
        self.pwd = pwd

        UsuarioORM.objects.create_user(
            username='est1@ied.co', email='est1@ied.co',
            password=pwd, rol='Estudiante', nivel_acceso=1, sede_id=1,
            first_name='Ana', last_name='García',
        )
        UsuarioORM.objects.create_user(
            username='est2@ied.co', email='est2@ied.co',
            password=pwd, rol='Estudiante', nivel_acceso=1, sede_id=2,
            first_name='Carlos', last_name='Pérez',
        )

    def test_contexto_incluye_estudiantes(self):
        self.client.login(username='admin2@ied.co', password=self.pwd)
        response = self.client.get('/admin/generar-otp/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('estudiantes', response.context)
        self.assertEqual(len(response.context['estudiantes']), 2)

    def test_estudiantes_solo_rol_estudiante(self):
        self.client.login(username='admin2@ied.co', password=self.pwd)
        response = self.client.get('/admin/generar-otp/')
        roles = [e['id'] for e in response.context['estudiantes']]
        self.assertEqual(len(roles), 2)

    def test_estudiantes_tienen_campos_esperados(self):
        self.client.login(username='admin2@ied.co', password=self.pwd)
        response = self.client.get('/admin/generar-otp/')
        est = response.context['estudiantes'][0]
        for campo in ('id', 'first_name', 'last_name', 'sede_id'):
            self.assertIn(campo, est)
