"""
Tests de aceptación HU-09 — Registrar Intervención en Bitácora de Seguimiento
Cubren los escenarios de Taiga contra Neon PostgreSQL real.
"""

from django.test import TestCase
from rest_framework.test import APIClient

from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.seguimientos.models import SeguimientoORM


class TestHU09SeguimientoAPI(TestCase):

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
        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co',
            email='coord@ied.co',
            password='Coord1234!',
            rol='Coordinador',
            nivel_acceso=3,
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

        self.alerta = AlertaORM.objects.create(
            modulo='MOD-01',
            estado='activa',
            nivel_riesgo='critico',
            descripcion='Estudiante presenta señales de abuso físico.',
            estudiante_id=42,
            docente_id=self.docente.pk,
        )

        self._url = f'/api/v1/alertas/{self.alerta.pk}/seguimientos/'
        self._payload_valido = {
            'tipo_intervencion': 'llamada',
            'observaciones': 'Se contactó al padre. Confirmó conocimiento de la situación.',
        }

    def test_docente_registra_seguimiento_exitoso(self):
        """
        Dado que el Docente está autenticado
        Cuando POST /api/v1/alertas/{id}/seguimientos/ con tipo y observaciones válidos
        Entonces el seguimiento se crea con timestamp del servidor.
        """
        self.client.force_authenticate(user=self.docente)

        response = self.client.post(self._url, self._payload_valido, format='json')

        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data['tipo_intervencion'], 'llamada')
        self.assertEqual(data['alerta_id'], self.alerta.pk)
        self.assertIsNotNone(data['timestamp'])
        self.assertIsNotNone(data['id'])

    def test_seguimiento_cambia_estado_alerta_a_en_seguimiento(self):
        """
        Dado que la alerta estaba 'activa'
        Cuando se registra un seguimiento
        Entonces el estado de la alerta pasa a 'en_seguimiento'.
        """
        self.client.force_authenticate(user=self.docente)

        self.client.post(self._url, self._payload_valido, format='json')

        self.alerta.refresh_from_db()
        self.assertEqual(self.alerta.estado, 'en_seguimiento')

    def test_coordinador_puede_registrar_seguimiento(self):
        """El Coordinador también tiene acceso para registrar intervenciones."""
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.post(self._url, self._payload_valido, format='json')

        self.assertEqual(response.status_code, 201)

    def test_tipo_reunion_es_valido(self):
        self.client.force_authenticate(user=self.docente)
        payload = {**self._payload_valido, 'tipo_intervencion': 'reunion'}

        response = self.client.post(self._url, payload, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['tipo_intervencion'], 'reunion')

    def test_tipo_citacion_es_valido(self):
        self.client.force_authenticate(user=self.docente)
        payload = {**self._payload_valido, 'tipo_intervencion': 'citacion'}

        response = self.client.post(self._url, payload, format='json')

        self.assertEqual(response.status_code, 201)

    def test_observaciones_vacias_devuelve_400(self):
        """
        Dado que el Docente envía observaciones vacías
        Cuando intenta registrar
        Entonces el sistema rechaza con 400 y no crea registro parcial.
        """
        self.client.force_authenticate(user=self.docente)
        payload = {**self._payload_valido, 'observaciones': ''}
        seguimientos_antes = SeguimientoORM.objects.count()

        response = self.client.post(self._url, payload, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(SeguimientoORM.objects.count(), seguimientos_antes)

    def test_tipo_invalido_devuelve_400(self):
        """Un tipo de intervención fuera del catálogo debe rechazarse con 400."""
        self.client.force_authenticate(user=self.docente)
        payload = {**self._payload_valido, 'tipo_intervencion': 'email'}

        response = self.client.post(self._url, payload, format='json')

        self.assertEqual(response.status_code, 400)

    def test_alerta_inexistente_devuelve_404(self):
        """Si la alerta_id no existe, el endpoint retorna 404."""
        self.client.force_authenticate(user=self.docente)
        url_inexistente = '/api/v1/alertas/99999/seguimientos/'

        response = self.client.post(url_inexistente, self._payload_valido, format='json')

        self.assertEqual(response.status_code, 404)

    def test_sin_autenticacion_devuelve_401(self):
        response = self.client.post(self._url, self._payload_valido, format='json')
        self.assertEqual(response.status_code, 401)

    def test_padre_no_puede_registrar_seguimiento(self):
        """Un usuario con rol 'Padre' debe recibir 403."""
        self.client.force_authenticate(user=self.padre)

        response = self.client.post(self._url, self._payload_valido, format='json')

        self.assertEqual(response.status_code, 403)
