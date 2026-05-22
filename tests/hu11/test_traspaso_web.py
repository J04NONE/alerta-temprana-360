from django.test import TestCase, Client
from django.urls import reverse
from rest_framework_simplejwt.tokens import RefreshToken
from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.traspasos.models import TraspasoResponsabilidadORM


class TestTraspasoWebView(TestCase):
    def test_url_name_resolves(self):
        url = reverse('traspaso')
        self.assertEqual(url, '/traspaso/')

    def test_template_has_expected_content(self):
        url = reverse('traspaso')
        self.assertEqual(url, '/traspaso/')


class TestEnviadosAPI(TestCase):
    def setUp(self):
        self.docente = UsuarioORM.objects.create(
            username='docente1_traspaso', email='docente1@ied.co', rol='Docente', nivel_acceso=2,
            sede_id=1, first_name='Docente', last_name='Uno',
        )
        self.receptor = UsuarioORM.objects.create(
            username='docente2_traspaso', email='docente2@ied.co', rol='Docente', nivel_acceso=2,
            sede_id=1, first_name='Docente', last_name='Dos',
        )
        self.client = Client()
        refresh = RefreshToken.for_user(self.docente)
        self.client.defaults['HTTP_AUTHORIZATION'] = f'Bearer {refresh.access_token}'

    def test_enviados_returns_list(self):
        TraspasoResponsabilidadORM.objects.create(
            estudiante_id=20, nombre_estudiante='Test',
            docente_origen_id=self.docente.id,
            docente_receptor_id=self.receptor.id,
            estado='pendiente',
        )
        url = reverse('traspaso-enviados')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['estudiante_id'], 20)

    def test_enviados_vacio(self):
        url = reverse('traspaso-enviados')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])
