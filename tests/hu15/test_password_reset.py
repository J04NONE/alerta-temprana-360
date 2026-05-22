"""
Tests de aceptación P-03 — Recuperación de Contraseña (RF-01)
Cubre: solicitud de token + restablecimiento con token.
"""

import hashlib
from datetime import datetime, timedelta, timezone

from django.test import TestCase
from rest_framework.test import APIClient

from at360.adapters.db.usuarios.models import UsuarioORM, OpcTokenResetORM


class TestSolicitarReset(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.usuario = UsuarioORM.objects.create_user(
            username='docente@ied.co',
            email='docente@ied.co',
            password='Original1234!',
            rol='Docente',
            nivel_acceso=2,
            sede_id=1,
        )

    def test_solicitud_con_correo_registrado_retorna_200(self):
        """
        Dado que existe una cuenta con el correo
        Cuando se solicita recuperación
        Entonces el sistema retorna 200 (mensaje genérico de seguridad)
        """
        response = self.client.post('/api/v1/password-reset/request/', {
            'correo': 'docente@ied.co',
        }, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertIn('detail', response.data)

    def test_solicitud_genera_token_en_db(self):
        """
        Y se persiste un token de recuperación en la DB
        """
        self.client.post('/api/v1/password-reset/request/', {
            'correo': 'docente@ied.co',
        }, format='json')

        self.assertTrue(OpcTokenResetORM.objects.filter(correo='docente@ied.co').exists())

    def test_solicitud_con_correo_no_registrado_retorna_200_mismo_mensaje(self):
        """
        Dado que NO existe cuenta con el correo
        Entonces se retorna el mismo mensaje genérico (200) por seguridad
        """
        response = self.client.post('/api/v1/password-reset/request/', {
            'correo': 'noexiste@email.com',
        }, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertIn('detail', response.data)

    def test_solicitud_invalida_devuelve_400(self):
        """Correo vacío debe ser rechazado."""
        response = self.client.post('/api/v1/password-reset/request/', {
            'correo': '',
        }, format='json')

        self.assertEqual(response.status_code, 400)

    def test_solicitud_invalida_sin_correo_devuelve_400(self):
        """Payload sin campo correo debe ser rechazado."""
        response = self.client.post('/api/v1/password-reset/request/', {}, format='json')

        self.assertEqual(response.status_code, 400)

    def test_solicitud_invalida_sin_payload_devuelve_400(self):
        """Payload vacío debe ser rechazado."""
        response = self.client.post('/api/v1/password-reset/request/', {}, format='json')

        self.assertEqual(response.status_code, 400)


class TestRestablecer(TestCase):

    def _crear_token(self, correo: str, raw_token: str, horas: float = 1, usado: bool = False) -> str:
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        OpcTokenResetORM.objects.create(
            correo=correo,
            token_hash=token_hash,
            expira_en=datetime.now(tz=timezone.utc) + timedelta(hours=horas),
            usado=usado,
        )
        return raw_token

    def setUp(self):
        self.client = APIClient()
        self.usuario = UsuarioORM.objects.create_user(
            username='docente@ied.co',
            email='docente@ied.co',
            password='Original1234!',
            rol='Docente',
            nivel_acceso=2,
            sede_id=1,
        )
        self.correo = 'docente@ied.co'
        self.token_valido = self._crear_token(self.correo, 'token-valido-fixture', horas=1)
        self.token_vencido = self._crear_token(self.correo, 'token-expirado', horas=-1)
        self.token_usado = self._crear_token(self.correo, 'token-ya-usado', horas=1, usado=True)

    def test_restablece_contrasena_exitosamente(self):
        """
        Dado que el usuario tiene un token válido
        Cuando envía token + nueva contraseña
        Entonces la contraseña se actualiza y retorna 200
        """
        response = self.client.post('/api/v1/password-reset/confirm/', {
            'correo': self.correo,
            'token': self.token_valido,
            'nueva_contrasena': 'NuevaPass1234!',
        }, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertIn('detail', response.data)

    def test_restablece_contrasena_persiste_en_db(self):
        """La nueva contraseña permite iniciar sesión."""
        self.client.post('/api/v1/password-reset/confirm/', {
            'correo': self.correo,
            'token': self.token_valido,
            'nueva_contrasena': 'NuevaPass1234!',
        }, format='json')

        login_resp = self.client.post('/api/token/', {
            'email': self.correo,
            'password': 'NuevaPass1234!',
        }, format='json')
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn('access', login_resp.data)

    def test_contrasena_anterior_ya_no_funciona(self):
        """La contraseña anterior debe quedar inválida después del restablecimiento."""
        self.client.post('/api/v1/password-reset/confirm/', {
            'correo': self.correo,
            'token': self.token_valido,
            'nueva_contrasena': 'NuevaPass1234!',
        }, format='json')

        login_resp = self.client.post('/api/token/', {
            'email': self.correo,
            'password': 'Original1234!',
        }, format='json')
        self.assertEqual(login_resp.status_code, 401)

    def test_token_invalido_devuelve_400(self):
        """Token que no existe en DB debe ser rechazado."""
        response = self.client.post('/api/v1/password-reset/confirm/', {
            'correo': self.correo,
            'token': 'token-que-no-existe',
            'nueva_contrasena': 'NuevaPass1234!',
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('detail', response.data)

    def test_token_vencido_devuelve_400(self):
        """Token expirado debe ser rechazado con mensaje claro."""
        response = self.client.post('/api/v1/password-reset/confirm/', {
            'correo': self.correo,
            'token': self.token_vencido,
            'nueva_contrasena': 'NuevaPass1234!',
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('detail', response.data)

    def test_token_ya_usado_devuelve_400(self):
        """Token ya utilizado debe ser rechazado."""
        response = self.client.post('/api/v1/password-reset/confirm/', {
            'correo': self.correo,
            'token': self.token_usado,
            'nueva_contrasena': 'NuevaPass1234!',
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('detail', response.data)

    def test_restablecer_marca_token_usado(self):
        """Tras usar el token, debe quedar marcado como usado en DB."""
        self.client.post('/api/v1/password-reset/confirm/', {
            'correo': self.correo,
            'token': self.token_valido,
            'nueva_contrasena': 'NuevaPass1234!',
        }, format='json')

        token_hash = hashlib.sha256(self.token_valido.encode()).hexdigest()
        token_db = OpcTokenResetORM.objects.get(token_hash=token_hash)
        self.assertTrue(token_db.usado)

    def test_contrasena_corta_devuelve_400(self):
        """Contraseña con menos de 8 caracteres debe ser rechazada."""
        response = self.client.post('/api/v1/password-reset/confirm/', {
            'correo': self.correo,
            'token': self.token_valido,
            'nueva_contrasena': 'Corta1',
        }, format='json')

        self.assertEqual(response.status_code, 400)

    def test_correo_no_coincide_con_token_devuelve_400(self):
        """Token generado para un correo no puede usarse con otro correo."""
        response = self.client.post('/api/v1/password-reset/confirm/', {
            'correo': 'otro@ied.co',
            'token': self.token_valido,
            'nueva_contrasena': 'NuevaPass1234!',
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('detail', response.data)
