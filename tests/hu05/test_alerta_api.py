"""
Tests de aceptación HU-05 — Registro de Alerta en Módulo SED
Cubren los escenarios de Taiga contra Neon PostgreSQL real.
"""

import unittest

from django.test import TestCase
from rest_framework.test import APIClient

from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM


class TestHU05RegistrarAlertaAPI(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.docente = UsuarioORM.objects.create_user(
            username='docente@ied.co',
            email='docente@ied.co',
            password='Docente1234!',
            rol='Docente',
            nivel_acceso=2,
            sede_id=1,
        )
        self.padre = UsuarioORM.objects.create_user(
            username='padre@gmail.com',
            email='padre@gmail.com',
            password='Padre1234!',
            rol='Padre',
            nivel_acceso=1,
            sede_id=1,
        )

        self._url = '/api/v1/alertas/registrar/'
        self._payload_valido = {
            'modulo': 'MOD-01',
            'descripcion': 'Estudiante presentó señales claras de abuso físico en el aula.',
            'estudiante_id': 42,
            'fecha_incidente': '2025-06-01T14:30:00Z',
            'estado_nna': 'estable',
        }

    def test_docente_registra_alerta_exitosa(self):
        """
        Dado que el Docente está autenticado
        Cuando POST /api/v1/alertas/registrar/ con módulo y descripción válidos
        Entonces la alerta se crea con estado 'activa' y nivel_riesgo correcto.
        """
        self.client.force_authenticate(user=self.docente)

        response = self.client.post(self._url, self._payload_valido, format='json')

        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data['estado'], 'activa')
        self.assertEqual(data['nivel_riesgo'], 'critico')
        self.assertEqual(data['modulo'], 'MOD-01')
        self.assertIsNotNone(data['id'])

    def test_alerta_critica_mod03_tiene_nivel_critico(self):
        """
        MOD-03 (Conducta Suicida) debe generar nivel_riesgo='critico'.
        """
        self.client.force_authenticate(user=self.docente)
        payload = {**self._payload_valido, 'modulo': 'MOD-03'}

        response = self.client.post(self._url, payload, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['nivel_riesgo'], 'critico')

    def test_alerta_mod05_tiene_nivel_medio(self):
        """
        MOD-05 (Maternidad/Paternidad Tempranas) debe generar nivel_riesgo='medio'.
        """
        self.client.force_authenticate(user=self.docente)
        payload = {**self._payload_valido, 'modulo': 'MOD-05'}

        response = self.client.post(self._url, payload, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['nivel_riesgo'], 'medio')

    def test_descripcion_vacia_devuelve_400_sin_registro_parcial(self):
        """
        Dado que el Docente no completa la descripción
        Cuando intenta guardar
        Entonces el sistema devuelve 400 y no crea ningún registro parcial.
        """
        self.client.force_authenticate(user=self.docente)
        payload = {**self._payload_valido, 'descripcion': ''}
        alertas_antes = AlertaORM.objects.count()

        response = self.client.post(self._url, payload, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(AlertaORM.objects.count(), alertas_antes)

    def test_modulo_invalido_devuelve_400(self):
        """
        Un módulo fuera del catálogo SED debe ser rechazado con 400.
        """
        self.client.force_authenticate(user=self.docente)
        payload = {**self._payload_valido, 'modulo': 'MOD-99'}

        response = self.client.post(self._url, payload, format='json')

        self.assertEqual(response.status_code, 400)

    def test_sin_autenticacion_devuelve_401(self):
        """
        Sin token JWT, el endpoint devuelve 401.
        """
        response = self.client.post(self._url, self._payload_valido, format='json')

        self.assertEqual(response.status_code, 401)

    def test_padre_no_puede_registrar_alerta(self):
        """
        Un usuario con rol 'Padre' (nivel_acceso=1) debe recibir 403.
        """
        self.client.force_authenticate(user=self.padre)

        response = self.client.post(self._url, self._payload_valido, format='json')

        self.assertEqual(response.status_code, 403)

    @unittest.skip('Pendiente HU-12: requiere tabla de asignación docente-estudiante')
    def test_docente_no_puede_registrar_alerta_de_estudiante_ajeno(self):
        """
        Dado que un Docente intenta registrar una alerta de un estudiante que no es suyo
        Cuando hace la petición
        Entonces el sistema la rechaza con HTTP 403.
        (Bloqueado: la verificación RLS requiere HU-12 — Carga Masiva de Datos Académicos)
        """
        self.client.force_authenticate(user=self.docente)
        payload = {**self._payload_valido, 'estudiante_id': 9999}

        response = self.client.post(self._url, payload, format='json')

        self.assertEqual(response.status_code, 403)
