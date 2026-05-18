import pytest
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


@pytest.mark.django_db
class TestHU01RegistroDocente:

    def test_registro_exitoso_crea_cuenta_nivel2(self, admin_autenticado):
        """
        Dado que el Administrador esta autenticado
        Cuando registra un Docente con correo, sede y rol
        Entonces el sistema crea la cuenta con Nivel 2 de acceso vinculado a esa sede
        """
        _, client = admin_autenticado

        response = client.post('/api/v1/usuarios/', {
            'correo': 'docente.nuevo@ied.co',
            'nombre_completo': 'Pedro Maestro',
            'sede_id': 1,
        }, format='json')

        assert response.status_code == 201
        assert response.data['correo'] == 'docente.nuevo@ied.co'
        assert response.data['rol'] == 'Docente'
        assert response.data['nivel_acceso'] == 2

    def test_registro_exitoso_persiste_en_db_con_sede(self, admin_autenticado):
        """
        Y el Docente puede autenticarse y ver solo los estudiantes de su sede
        (verifica persistencia y sede correcta en DB)
        """
        _, client = admin_autenticado

        client.post('/api/v1/usuarios/', {
            'correo': 'docente.persistido@ied.co',
            'nombre_completo': 'Lucia Profesora',
            'sede_id': 3,
        }, format='json')

        docente = UsuarioORM.objects.get(email='docente.persistido@ied.co')
        assert docente.nivel_acceso == 2
        assert docente.sede_id == 3
        assert docente.rol == 'Docente'

    def test_registro_exitoso_genera_log_auditoria(self, admin_autenticado):
        """
        Y se genera un log de auditoria con el evento de creacion
        """
        admin, client = admin_autenticado

        client.post('/api/v1/usuarios/', {
            'correo': 'docente.auditado@ied.co',
            'nombre_completo': 'Carlos Docente',
            'sede_id': 2,
        }, format='json')

        log = LogAuditoriaORM.objects.get(evento='DOCENTE_CREADO')
        assert log.actor_correo == admin.email
        assert log.detalle['correo'] == 'docente.auditado@ied.co'
        assert log.detalle['sede_id'] == 2

    def test_rechazo_correo_duplicado_mensaje_exacto(self, admin_autenticado, db):
        """
        Dado que ya existe un Docente con ese correo
        Cuando el Admin intenta registrar otro con el mismo correo
        Entonces el sistema rechaza con el mensaje exacto y no crea duplicado
        """
        _, client = admin_autenticado
        UsuarioORM.objects.create_user(
            username='existente@ied.co',
            email='existente@ied.co',
            password='pass123',
            rol='Docente',
            nivel_acceso=2,
            sede_id=1,
        )

        response = client.post('/api/v1/usuarios/', {
            'correo': 'existente@ied.co',
            'nombre_completo': 'Duplicado Intento',
            'sede_id': 1,
        }, format='json')

        assert response.status_code == 400
        assert response.data['detail'] == 'El correo ya está registrado en el sistema'
        assert UsuarioORM.objects.filter(email='existente@ied.co').count() == 1

    def test_no_admin_recibe_403_forbidden(self, client, db):
        """
        Solo el Administrador de TI puede registrar docentes — otros roles reciben 403
        """
        docente_sin_permiso = UsuarioORM.objects.create_user(
            username='docente@ied.co',
            email='docente@ied.co',
            password='pass123',
            rol='Docente',
            nivel_acceso=2,
            sede_id=1,
        )
        client.force_authenticate(user=docente_sin_permiso)

        response = client.post('/api/v1/usuarios/', {
            'correo': 'nuevo@ied.co',
            'nombre_completo': 'Nuevo Intento',
            'sede_id': 1,
        }, format='json')

        assert response.status_code == 403
