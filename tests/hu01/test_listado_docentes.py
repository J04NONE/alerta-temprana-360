"""
Tests para GET /api/v1/usuarios/docentes/ — Listado de docentes
"""
import pytest
from rest_framework.test import APIClient
from at360.adapters.db.usuarios.models import UsuarioORM


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def admin_autenticado(client, db):
    admin = UsuarioORM.objects.create_user(
        username='admin@ied.co',
        email='admin@ied.co',
        password='Admin1234!',
        rol='AdminTI',
        nivel_acceso=5,
        sede_id=1,
    )
    client.force_authenticate(user=admin)
    return admin, client


@pytest.fixture
def docentes_en_db(db):
    """Crea 3 docentes de prueba en distintas sedes."""
    docentes = []
    for i, (nombre, sede) in enumerate([
        ('Carlos Profesor', 1),
        ('Lucia Docente', 2),
        ('Pedro Maestro', 3),
    ], start=1):
        d = UsuarioORM.objects.create_user(
            username=f'docente{i}@ied.co',
            email=f'docente{i}@ied.co',
            password='pass123',
            first_name=nombre,
            rol='Docente',
            nivel_acceso=2,
            sede_id=sede,
        )
        docentes.append(d)
    return docentes


@pytest.mark.django_db
class TestDocenteListView:

    def test_lista_solo_docentes(self, admin_autenticado, docentes_en_db):
        """
        Dado que existen usuarios con diferentes roles
        Cuando se consulta GET /api/v1/usuarios/docentes/
        Entonces solo se retornan los que tienen rol='Docente'
        """
        _, client = admin_autenticado

        UsuarioORM.objects.create_user(
            username='admin2@ied.co', email='admin2@ied.co',
            password='pass123', rol='AdminTI', nivel_acceso=5, sede_id=1,
        )

        response = client.get('/api/v1/usuarios/docentes/')
        assert response.status_code == 200
        assert len(response.data) == 3
        for item in response.data:
            assert item['rol'] == 'Docente'

    def test_lista_vacia_cuando_no_hay_docentes(self, admin_autenticado):
        """
        Dado que no existen docentes en el sistema
        Cuando se consulta GET /api/v1/usuarios/docentes/
        Entonces se retorna una lista vacía
        """
        _, client = admin_autenticado
        response = client.get('/api/v1/usuarios/docentes/')
        assert response.status_code == 200
        assert response.data == []

    def test_lista_ordenada_por_nombre(self, admin_autenticado, docentes_en_db):
        """
        Dado que existen docentes registrados
        Cuando se consulta GET /api/v1/usuarios/docentes/
        Entonces se retornan ordenados alfabéticamente por first_name
        """
        _, client = admin_autenticado
        response = client.get('/api/v1/usuarios/docentes/')
        nombres = [item['first_name'] for item in response.data]
        assert nombres == sorted(nombres)

    def test_campos_retornados_contienen_info_esperada(self, admin_autenticado, docentes_en_db):
        """
        Dado un docente registrado con datos completos
        Cuando se consulta GET /api/v1/usuarios/docentes/
        Entonces cada item contiene id, email, first_name, rol, nivel_acceso, sede_id
        """
        _, client = admin_autenticado
        response = client.get('/api/v1/usuarios/docentes/')
        item = response.data[0]

        assert 'id' in item
        assert 'email' in item
        assert 'first_name' in item
        assert 'rol' in item
        assert 'nivel_acceso' in item
        assert 'sede_id' in item
        assert item['email'] == 'docente1@ied.co'
        assert item['first_name'] == 'Carlos Profesor'
        assert item['rol'] == 'Docente'
        assert item['nivel_acceso'] == 2
        assert item['sede_id'] == 1

    def test_sin_autenticacion_recibe_401(self, client, db):
        """
        Dado que el usuario no está autenticado
        Cuando se consulta GET /api/v1/usuarios/docentes/
        Entonces se retorna 401 Unauthorized
        """
        response = client.get('/api/v1/usuarios/docentes/')
        assert response.status_code == 401
