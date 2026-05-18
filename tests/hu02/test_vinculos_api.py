"""
Tests de aceptación HU-02 — Vinculación de Padre mediante OTP
Cubren los 3 scenarios de Taiga contra Neon PostgreSQL real.
"""

import hashlib
from datetime import datetime, timedelta, timezone

import pytest
from rest_framework.test import APIClient

from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM
from at360.adapters.db.vinculos.models import OTPTokenORM, VinculoPadreEstudianteORM


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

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
def otp_valido(db):
    """OTP válido en DB para estudiante_id=42 con vigencia de 72h."""
    raw_token = 'test-raw-otp-valido-abc123'
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    OTPTokenORM.objects.create(
        token_hash=token_hash,
        estudiante_id=42,
        valid_until=datetime.now(tz=timezone.utc) + timedelta(hours=72),
        usado=False,
    )
    return raw_token


@pytest.fixture
def otp_vencido(db):
    """OTP con valid_until en el pasado."""
    raw_token = 'test-raw-otp-vencido-xyz'
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    OTPTokenORM.objects.create(
        token_hash=token_hash,
        estudiante_id=42,
        valid_until=datetime.now(tz=timezone.utc) - timedelta(hours=1),
        usado=False,
    )
    return raw_token


@pytest.fixture
def otp_ya_usado(db):
    """OTP con usado=True."""
    raw_token = 'test-raw-otp-usado-qrs'
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    OTPTokenORM.objects.create(
        token_hash=token_hash,
        estudiante_id=42,
        valid_until=datetime.now(tz=timezone.utc) + timedelta(hours=72),
        usado=True,
    )
    return raw_token


# ---------------------------------------------------------------------------
# T-02.2: POST /api/v1/vinculos/generar-otp/
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestGenerarOTP:

    def test_admin_genera_otp_exitosamente(self, admin_autenticado):
        """
        Dado que el Administrador de TI está autenticado
        Cuando solicita generar un OTP para el estudiante 42
        Entonces el sistema retorna el token raw y lo persiste como hash en la DB
        """
        _, client = admin_autenticado

        response = client.post('/api/v1/vinculos/generar-otp/', {'estudiante_id': 42}, format='json')

        assert response.status_code == 201
        assert 'token' in response.data
        assert 'valid_until' in response.data
        assert response.data['estudiante_id'] == 42

        raw_token = response.data['token']
        expected_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        assert OTPTokenORM.objects.filter(token_hash=expected_hash).exists()

    def test_otp_persiste_con_hash_no_raw(self, admin_autenticado):
        """
        Y en la DB solo se almacena el hash SHA-256 (nunca el raw — Ley 1581)
        """
        _, client = admin_autenticado
        response = client.post('/api/v1/vinculos/generar-otp/', {'estudiante_id': 10}, format='json')

        raw_token = response.data['token']
        assert not OTPTokenORM.objects.filter(token_hash=raw_token).exists()
        assert OTPTokenORM.objects.filter(
            token_hash=hashlib.sha256(raw_token.encode()).hexdigest()
        ).exists()

    def test_no_admin_recibe_403(self, client, db):
        """
        Solo el Administrador de TI puede generar OTPs
        """
        docente = UsuarioORM.objects.create_user(
            username='docente@ied.co', email='docente@ied.co',
            password='pass', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        client.force_authenticate(user=docente)

        response = client.post('/api/v1/vinculos/generar-otp/', {'estudiante_id': 1}, format='json')
        assert response.status_code == 403

    def test_sin_autenticacion_recibe_401(self, client, db):
        response = client.post('/api/v1/vinculos/generar-otp/', {'estudiante_id': 1}, format='json')
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# T-02.3 + T-02.4: POST /api/v1/vinculos/registro-padre/
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestRegistroPadre:

    def test_registro_exitoso_retorna_jwt_y_crea_cuenta(self, client, otp_valido):
        """
        Scenario 1 (Taiga):
        Dado que la institución generó un OTP para el acudiente verificado de "Juan García"
        Cuando el Padre ingresa el OTP en el formulario de registro
        Entonces el sistema valida el token, crea la relación ParentStudent
        Y el Padre recibe JWT de acceso
        """
        response = client.post('/api/v1/vinculos/registro-padre/', {
            'token': otp_valido,
            'correo': 'carlos.padre@gmail.com',
            'nombre_completo': 'Carlos Rodríguez',
            'sede_id': 1,
        }, format='json')

        assert response.status_code == 201
        assert 'access' in response.data
        assert 'refresh' in response.data
        assert response.data['padre']['rol'] == 'Padre'
        assert response.data['padre']['nivel_acceso'] == 1
        assert response.data['padre']['estudiante_id'] == 42

    def test_registro_exitoso_crea_usuario_en_db(self, client, otp_valido):
        """
        Y la cuenta del Padre queda persistida en la DB
        """
        client.post('/api/v1/vinculos/registro-padre/', {
            'token': otp_valido,
            'correo': 'mama@gmail.com',
            'nombre_completo': 'Mamá Rodríguez',
            'sede_id': 1,
        }, format='json')

        padre = UsuarioORM.objects.get(email='mama@gmail.com')
        assert padre.rol == 'Padre'
        assert padre.nivel_acceso == 1

    def test_registro_exitoso_marca_otp_usado(self, client, otp_valido):
        """
        Y el token queda marcado como "utilizado" y no puede reutilizarse
        """
        client.post('/api/v1/vinculos/registro-padre/', {
            'token': otp_valido,
            'correo': 'padre.marcado@gmail.com',
            'nombre_completo': 'Padre Marcado',
            'sede_id': 1,
        }, format='json')

        hash_ = hashlib.sha256(otp_valido.encode()).hexdigest()
        otp_db = OTPTokenORM.objects.get(token_hash=hash_)
        assert otp_db.usado is True

    def test_registro_exitoso_crea_vinculo_padre_estudiante(self, client, otp_valido):
        """
        Y se crea el vínculo ParentStudent entre el Padre y el Estudiante
        """
        client.post('/api/v1/vinculos/registro-padre/', {
            'token': otp_valido,
            'correo': 'vinculo@gmail.com',
            'nombre_completo': 'Padre Vinculado',
            'sede_id': 1,
        }, format='json')

        padre = UsuarioORM.objects.get(email='vinculo@gmail.com')
        assert VinculoPadreEstudianteORM.objects.filter(
            padre_id=padre.pk,
            estudiante_id=42,
        ).exists()

    def test_registro_exitoso_genera_log_auditoria(self, client, otp_valido):
        """
        Y se genera log de auditoría con: quién se vinculó, cuándo y a qué estudiante
        """
        client.post('/api/v1/vinculos/registro-padre/', {
            'token': otp_valido,
            'correo': 'audit.padre@gmail.com',
            'nombre_completo': 'Padre Auditado',
            'sede_id': 2,
        }, format='json')

        log = LogAuditoriaORM.objects.get(evento='PADRE_VINCULADO')
        assert log.actor_correo == 'audit.padre@gmail.com'
        assert log.detalle['estudiante_id'] == 42

    def test_token_vencido_retorna_mensaje_exacto_taiga(self, client, otp_vencido):
        """
        Scenario 2 (Taiga):
        Dado que el OTP tiene más de 72 horas desde su generación
        Cuando el Padre intenta usarlo
        Entonces el sistema rechaza con el mensaje exacto de Taiga
        """
        response = client.post('/api/v1/vinculos/registro-padre/', {
            'token': otp_vencido,
            'correo': 'tarde@gmail.com',
            'nombre_completo': 'Llegó Tarde',
            'sede_id': 1,
        }, format='json')

        assert response.status_code == 400
        assert response.data['detail'] == (
            'El token de vinculación ha vencido. Solicite uno nuevo en la institución.'
        )

    def test_token_ya_usado_retorna_mensaje_exacto_taiga(self, client, otp_ya_usado):
        """
        Scenario 3 (Taiga):
        Dado que un Padre intenta usar un OTP ya utilizado
        Entonces el sistema rechaza con el mensaje exacto de Taiga
        """
        response = client.post('/api/v1/vinculos/registro-padre/', {
            'token': otp_ya_usado,
            'correo': 'duplicado@gmail.com',
            'nombre_completo': 'Duplicado',
            'sede_id': 1,
        }, format='json')

        assert response.status_code == 400
        assert response.data['detail'] == 'Este token ya fue utilizado. Cada token es de un solo uso.'

    def test_token_invalido_retorna_400(self, client, db):
        """
        Dado que el Padre ingresa un token que no existe en el sistema
        Entonces el sistema rechaza con 400
        """
        response = client.post('/api/v1/vinculos/registro-padre/', {
            'token': 'token-que-no-existe-nunca',
            'correo': 'fantasma@gmail.com',
            'nombre_completo': 'Token Fantasma',
            'sede_id': 1,
        }, format='json')

        assert response.status_code == 400
        assert 'detail' in response.data

    def test_token_vencido_no_crea_cuenta(self, client, otp_vencido):
        """
        Y no se crea ninguna cuenta ni vínculo cuando el token está vencido
        """
        client.post('/api/v1/vinculos/registro-padre/', {
            'token': otp_vencido,
            'correo': 'novaccount@gmail.com',
            'nombre_completo': 'Sin Cuenta',
            'sede_id': 1,
        }, format='json')

        assert not UsuarioORM.objects.filter(email='novaccount@gmail.com').exists()
