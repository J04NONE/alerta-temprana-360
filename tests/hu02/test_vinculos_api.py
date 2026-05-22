"""
Tests de aceptación HU-02 — Vinculación de Padre mediante OTP
Cubren los 3 scenarios de Taiga contra Neon PostgreSQL real.
"""

import hashlib
from datetime import datetime, timedelta, timezone

from django.test import TestCase
from rest_framework.test import APIClient

from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM
from at360.adapters.db.vinculos.models import OTPTokenORM, VinculoPadreEstudianteORM


# ---------------------------------------------------------------------------
# T-02.2: POST /api/v1/vinculos/generar-otp/
# ---------------------------------------------------------------------------

class TestGenerarOTP(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.admin = UsuarioORM.objects.create_user(
            username='admin@ied.co',
            email='admin@ied.co',
            password='Admin1234!',
            rol='AdminTI',
            nivel_acceso=5,
            sede_id=1,
        )
        self.client.force_authenticate(user=self.admin)

    def test_admin_genera_otp_exitosamente(self):
        """
        Dado que el Administrador de TI está autenticado
        Cuando solicita generar un OTP para el estudiante 42
        Entonces el sistema retorna el token raw y lo persiste como hash en la DB
        """
        response = self.client.post('/api/v1/vinculos/generar-otp/', {'estudiante_id': 42}, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertIn('token', response.data)
        self.assertIn('valid_until', response.data)
        self.assertEqual(response.data['estudiante_id'], 42)

        raw_token = response.data['token']
        expected_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        self.assertTrue(OTPTokenORM.objects.filter(token_hash=expected_hash).exists())

    def test_otp_persiste_con_hash_no_raw(self):
        """
        Y en la DB solo se almacena el hash SHA-256 (nunca el raw — Ley 1581)
        """
        response = self.client.post('/api/v1/vinculos/generar-otp/', {'estudiante_id': 10}, format='json')

        raw_token = response.data['token']
        self.assertFalse(OTPTokenORM.objects.filter(token_hash=raw_token).exists())
        self.assertTrue(OTPTokenORM.objects.filter(
            token_hash=hashlib.sha256(raw_token.encode()).hexdigest()
        ).exists())

    def test_no_admin_recibe_403(self):
        """
        Solo el Administrador de TI puede generar OTPs
        """
        client = APIClient()
        docente = UsuarioORM.objects.create_user(
            username='docente@ied.co', email='docente@ied.co',
            password='pass', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        client.force_authenticate(user=docente)

        response = client.post('/api/v1/vinculos/generar-otp/', {'estudiante_id': 1}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_sin_autenticacion_recibe_401(self):
        client = APIClient()
        response = client.post('/api/v1/vinculos/generar-otp/', {'estudiante_id': 1}, format='json')
        self.assertEqual(response.status_code, 401)


# ---------------------------------------------------------------------------
# T-02.3 + T-02.4: POST /api/v1/vinculos/registro-padre/
# ---------------------------------------------------------------------------

class TestRegistroPadre(TestCase):

    def _create_otp(self, raw_token: str, estudiante_id: int = 42, horas: float = 72, usado: bool = False) -> str:
        """Inserta un OTP en DB y retorna el raw_token para usarlo en los tests."""
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        OTPTokenORM.objects.create(
            token_hash=token_hash,
            estudiante_id=estudiante_id,
            valid_until=datetime.now(tz=timezone.utc) + timedelta(hours=horas),
            usado=usado,
        )
        return raw_token

    def setUp(self):
        self.client = APIClient()
        self.otp_valido = self._create_otp('fixture-otp-valido-1', horas=72)
        self.otp_vencido = self._create_otp('fixture-otp-expirado-2', horas=-1)
        self.otp_ya_usado = self._create_otp('fixture-otp-utilizado-3', horas=72, usado=True)

    def test_registro_exitoso_retorna_jwt_y_crea_cuenta(self):
        """
        Scenario 1 (Taiga):
        Dado que la institución generó un OTP para el acudiente verificado de "Juan García"
        Cuando el Padre ingresa el OTP en el formulario de registro
        Entonces el sistema valida el token, crea la relación ParentStudent
        Y el Padre recibe JWT de acceso
        """
        response = self.client.post('/api/v1/vinculos/registro-padre/', {
            'token': self.otp_valido,
            'correo': 'carlos.padre@gmail.com',
            'nombre_completo': 'Carlos Rodríguez',
            'sede_id': 1,
            'contrasena': 'Padre1234!',
        }, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['padre']['rol'], 'Padre')
        self.assertEqual(response.data['padre']['nivel_acceso'], 1)
        self.assertEqual(response.data['padre']['estudiante_id'], 42)

    def test_registro_exitoso_crea_usuario_en_db(self):
        """
        Y la cuenta del Padre queda persistida en la DB
        """
        self.client.post('/api/v1/vinculos/registro-padre/', {
            'token': self.otp_valido,
            'correo': 'mama@gmail.com',
            'nombre_completo': 'Mamá Rodríguez',
            'sede_id': 1,
            'contrasena': 'Padre1234!',
        }, format='json')

        padre = UsuarioORM.objects.get(email='mama@gmail.com')
        self.assertEqual(padre.rol, 'Padre')
        self.assertEqual(padre.nivel_acceso, 1)

    def test_registro_exitoso_marca_otp_usado(self):
        """
        Y el token queda marcado como "utilizado" y no puede reutilizarse
        """
        self.client.post('/api/v1/vinculos/registro-padre/', {
            'token': self.otp_valido,
            'correo': 'padre.marcado@gmail.com',
            'nombre_completo': 'Padre Marcado',
            'sede_id': 1,
            'contrasena': 'Padre1234!',
        }, format='json')

        hash_ = hashlib.sha256(self.otp_valido.encode()).hexdigest()
        otp_db = OTPTokenORM.objects.get(token_hash=hash_)
        self.assertTrue(otp_db.usado)

    def test_registro_exitoso_crea_vinculo_padre_estudiante(self):
        """
        Y se crea el vínculo ParentStudent entre el Padre y el Estudiante
        """
        self.client.post('/api/v1/vinculos/registro-padre/', {
            'token': self.otp_valido,
            'correo': 'vinculo@gmail.com',
            'nombre_completo': 'Padre Vinculado',
            'sede_id': 1,
            'contrasena': 'Padre1234!',
        }, format='json')

        padre = UsuarioORM.objects.get(email='vinculo@gmail.com')
        self.assertTrue(VinculoPadreEstudianteORM.objects.filter(
            padre_id=padre.pk,
            estudiante_id=42,
        ).exists())

    def test_registro_exitoso_genera_log_auditoria(self):
        """
        Y se genera log de auditoría con: quién se vinculó, cuándo y a qué estudiante
        """
        self.client.post('/api/v1/vinculos/registro-padre/', {
            'token': self.otp_valido,
            'correo': 'audit.padre@gmail.com',
            'nombre_completo': 'Padre Auditado',
            'sede_id': 2,
            'contrasena': 'Padre1234!',
        }, format='json')

        log = LogAuditoriaORM.objects.get(evento='PADRE_VINCULADO')
        self.assertEqual(log.actor_correo, 'audit.padre@gmail.com')
        self.assertEqual(log.detalle['estudiante_id'], 42)

    def test_token_vencido_retorna_mensaje_exacto_taiga(self):
        """
        Scenario 2 (Taiga):
        Dado que el OTP tiene más de 72 horas desde su generación
        Cuando el Padre intenta usarlo
        Entonces el sistema rechaza con el mensaje exacto de Taiga
        """
        response = self.client.post('/api/v1/vinculos/registro-padre/', {
            'token': self.otp_vencido,
            'correo': 'tarde@gmail.com',
            'nombre_completo': 'Llegó Tarde',
            'sede_id': 1,
            'contrasena': 'Padre1234!',
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data['detail'],
            'El token de vinculación ha vencido. Solicite uno nuevo en la institución.',
        )

    def test_token_ya_usado_retorna_mensaje_exacto_taiga(self):
        """
        Scenario 3 (Taiga):
        Dado que un Padre intenta usar un OTP ya utilizado
        Entonces el sistema rechaza con el mensaje exacto de Taiga
        """
        response = self.client.post('/api/v1/vinculos/registro-padre/', {
            'token': self.otp_ya_usado,
            'correo': 'duplicado@gmail.com',
            'nombre_completo': 'Duplicado',
            'sede_id': 1,
            'contrasena': 'Padre1234!',
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data['detail'], 'Este token ya fue utilizado. Cada token es de un solo uso.')

    def test_token_invalido_retorna_400(self):
        """
        Dado que el Padre ingresa un token que no existe en el sistema
        Entonces el sistema rechaza con 400
        """
        response = self.client.post('/api/v1/vinculos/registro-padre/', {
            'token': 'token-que-no-existe-nunca',
            'correo': 'fantasma@gmail.com',
            'nombre_completo': 'Token Fantasma',
            'sede_id': 1,
            'contrasena': 'Padre1234!',
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('detail', response.data)

    def test_token_vencido_no_crea_cuenta(self):
        """
        Y no se crea ninguna cuenta ni vínculo cuando el token está vencido
        """
        self.client.post('/api/v1/vinculos/registro-padre/', {
            'token': self.otp_vencido,
            'correo': 'novaccount@gmail.com',
            'nombre_completo': 'Sin Cuenta',
            'sede_id': 1,
            'contrasena': 'Padre1234!',
        }, format='json')

        self.assertFalse(UsuarioORM.objects.filter(email='novaccount@gmail.com').exists())
