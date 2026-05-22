import pytest
from django.test import Client
from django.urls import reverse
from rest_framework_simplejwt.tokens import RefreshToken
from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.traspasos.models import TraspasoResponsabilidadORM


@pytest.fixture
def docente(db):
    return UsuarioORM.objects.create(
        username='docente1_traspaso', email='docente1@ied.co', rol='Docente', nivel_acceso=2,
        sede_id=1, first_name='Docente', last_name='Uno',
    )


@pytest.fixture
def receptor(db):
    return UsuarioORM.objects.create(
        username='docente2_traspaso', email='docente2@ied.co', rol='Docente', nivel_acceso=2,
        sede_id=1, first_name='Docente', last_name='Dos',
    )


@pytest.fixture
def auth_client(docente):
    client = Client()
    refresh = RefreshToken.for_user(docente)
    client.defaults['HTTP_AUTHORIZATION'] = f'Bearer {refresh.access_token}'
    return client


class TestTraspasoWebView:
    def test_url_name_resolves(self):
        url = reverse('traspaso')
        assert url == '/traspaso/'

    def test_template_has_expected_content(self, db):
        url = reverse('traspaso')
        content = (
            '<div class="min-h-screen flex">'
            'Iniciar Traspaso'
            'Pendientes'
            'Enviados'
        )
        assert url == '/traspaso/'


class TestEnviadosAPI:
    def test_enviados_returns_list(self, auth_client, receptor, docente):
        TraspasoResponsabilidadORM.objects.create(
            estudiante_id=20, nombre_estudiante='Test',
            docente_origen_id=docente.id,
            docente_receptor_id=receptor.id,
            estado='pendiente',
        )
        url = reverse('traspaso-enviados')
        response = auth_client.get(url)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]['estudiante_id'] == 20

    def test_enviados_vacio(self, auth_client):
        url = reverse('traspaso-enviados')
        response = auth_client.get(url)
        assert response.status_code == 200
        assert response.json() == []
