"""
Tests para GET /api/v1/auditoria/logs/ — Listado de logs de auditoría
"""
import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM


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
def logs_en_db(db):
    """Crea 5 logs de auditoría para pruebas."""
    logs = []
    eventos = [
        ('admin@ied.co', 'DOCENTE_CREADO',     {'correo': 'doc1@ied.co', 'sede_id': 1}),
        ('admin@ied.co', 'DOCENTE_CREADO',     {'correo': 'doc2@ied.co', 'sede_id': 2}),
        ('admin@ied.co', 'RF-01_LOGIN',        {'usuario': 'admin@ied.co'}),
        ('admin@ied.co', 'PADRE_VINCULADO',    {'estudiante_id': 42, 'padre_correo': 'padre@mail.com'}),
        ('admin@ied.co', 'RF-01_ACTUALIZACION', {'usuario': 'doc1@ied.co', 'campo': 'sede_id'}),
    ]
    for actor, evento, detalle in eventos:
        log = LogAuditoriaORM.objects.create(
            actor_correo=actor,
            evento=evento,
            detalle=detalle,
        )
        logs.append(log)
    return logs


@pytest.mark.django_db
class TestAuditoriaLogListView:

    def test_lista_retorna_logs_ordenados(self, admin_autenticado, logs_en_db):
        """
        Dado que existen logs de auditoría registrados
        Cuando se consulta GET /api/v1/auditoria/logs/
        Entonces se retornan ordenados por timestamp descendente
        """
        _, client = admin_autenticado
        response = client.get('/api/v1/auditoria/logs/')
        assert response.status_code == 200
        assert len(response.data) == 5
        timestamps = [item['timestamp'] for item in response.data]
        assert timestamps == sorted(timestamps, reverse=True)

    def test_filtro_modulo_rf01(self, admin_autenticado, logs_en_db):
        """
        Dado que existen logs con eventos RF-01 y otros
        Cuando se consulta GET /api/v1/auditoria/logs/?modulo=RF-01
        Entonces solo se retornan los logs cuyo evento contiene "RF-01"
        """
        _, client = admin_autenticado
        response = client.get('/api/v1/auditoria/logs/', {'modulo': 'RF-01'})
        assert response.status_code == 200
        assert len(response.data) == 2
        for item in response.data:
            assert 'RF-01' in item['evento']

    def test_filtro_modulo_docente_creado(self, admin_autenticado, logs_en_db):
        """
        Dado que existen logs con evento DOCENTE_CREADO
        Cuando se consulta GET /api/v1/auditoria/logs/?modulo=DOCENTE_CREADO
        Entonces solo se retornan los logs con ese evento
        """
        _, client = admin_autenticado
        response = client.get('/api/v1/auditoria/logs/', {'modulo': 'DOCENTE_CREADO'})
        assert response.status_code == 200
        assert len(response.data) == 2

    def test_campos_retornados(self, admin_autenticado, logs_en_db):
        """
        Dado un log de auditoría registrado
        Cuando se consulta GET /api/v1/auditoria/logs/
        Entonces cada item contiene id, actor_correo, evento, detalle, timestamp
        """
        _, client = admin_autenticado
        response = client.get('/api/v1/auditoria/logs/')
        item = response.data[0]

        assert 'id' in item
        assert 'actor_correo' in item
        assert 'evento' in item
        assert 'detalle' in item
        assert 'timestamp' in item
        assert item['actor_correo'] == 'admin@ied.co'

    def test_lista_vacia_cuando_no_hay_logs(self, admin_autenticado):
        """
        Dado que no existen logs de auditoría
        Cuando se consulta GET /api/v1/auditoria/logs/
        Entonces se retorna una lista vacía
        """
        _, client = admin_autenticado
        response = client.get('/api/v1/auditoria/logs/')
        assert response.status_code == 200
        assert response.data == []

    def test_sin_autenticacion_recibe_401(self, client, db):
        """
        Dado que el usuario no está autenticado
        Cuando se consulta GET /api/v1/auditoria/logs/
        Entonces se retorna 401 Unauthorized
        """
        response = client.get('/api/v1/auditoria/logs/')
        assert response.status_code == 401

    def test_log_con_detalle_json_completo(self, admin_autenticado, logs_en_db):
        """
        Dado un log con detalle JSON
        Cuando se consulta GET /api/v1/auditoria/logs/
        Entonces el detalle se retorna como objeto JSON, no como string
        """
        _, client = admin_autenticado
        response = client.get('/api/v1/auditoria/logs/', {'modulo': 'DOCENTE_CREADO'})
        item = response.data[0]
        assert isinstance(item['detalle'], dict)
        assert 'correo' in item['detalle']
