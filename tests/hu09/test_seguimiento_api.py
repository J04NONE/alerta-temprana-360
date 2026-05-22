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


# ---------------------------------------------------------------------------
# Casos borde HU-09 — estado previo, acceso de coordinador, campos respuesta
# ---------------------------------------------------------------------------

class TestHU09SeguimientoEdgeCases(TestCase):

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

        self.alerta = AlertaORM.objects.create(
            modulo='MOD-01',
            estado='en_seguimiento',
            nivel_riesgo='critico',
            descripcion='Alerta ya en proceso de seguimiento.',
            estudiante_id=42,
            docente_id=self.docente.pk,
        )

        self._url = f'/api/v1/alertas/{self.alerta.pk}/seguimientos/'
        self._payload_valido = {
            'tipo_intervencion': 'llamada',
            'observaciones': 'Se contactó al padre. Confirmó conocimiento de la situación.',
        }

    def test_seguimiento_en_alerta_ya_en_seguimiento_no_cambia_estado(self):
        """
        Dado que la alerta ya está en estado 'en_seguimiento'
        Cuando se registra un nuevo seguimiento
        Entonces el sistema responde 201 y el estado sigue siendo 'en_seguimiento'.
        """
        self.client.force_authenticate(user=self.docente)

        response = self.client.post(self._url, self._payload_valido, format='json')

        self.assertEqual(response.status_code, 201)
        self.alerta.refresh_from_db()
        self.assertEqual(self.alerta.estado, 'en_seguimiento')

    def test_coordinador_puede_registrar_en_alerta_ajena(self):
        """
        Dado que el Coordinador intenta registrar en una alerta de otro docente
        Cuando POST /api/v1/alertas/{id}/seguimientos/
        Entonces recibe 201 (el coordinador tiene acceso a todas las alertas).
        """
        otro_docente = UsuarioORM.objects.create_user(
            username='otro@ied.co', email='otro@ied.co',
            password='Otro1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        alerta_ajena = AlertaORM.objects.create(
            modulo='MOD-02', estado='en_seguimiento', nivel_riesgo='alto',
            descripcion='Alerta registrada por otro docente.',
            estudiante_id=99, docente_id=otro_docente.pk,
        )
        url_ajena = f'/api/v1/alertas/{alerta_ajena.pk}/seguimientos/'
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.post(url_ajena, self._payload_valido, format='json')

        self.assertEqual(response.status_code, 201)

    def test_respuesta_201_incluye_todos_los_campos_esperados(self):
        """
        Dado que el Docente registra un seguimiento válido
        Cuando POST /api/v1/alertas/{id}/seguimientos/ responde 201
        Entonces el cuerpo incluye: id, alerta_id, actor_id, tipo_intervencion,
        observaciones, timestamp.
        """
        self.client.force_authenticate(user=self.docente)

        response = self.client.post(self._url, self._payload_valido, format='json')

        self.assertEqual(response.status_code, 201)
        data = response.json()
        for campo in ('id', 'alerta_id', 'actor_id', 'tipo_intervencion', 'observaciones', 'timestamp'):
            self.assertIn(campo, data)

    def test_tipo_llamada_es_valido(self):
        """
        tipo_intervencion='llamada' es un valor del catálogo y debe aceptarse con 201.
        """
        self.client.force_authenticate(user=self.docente)
        payload = {**self._payload_valido, 'tipo_intervencion': 'llamada'}

        response = self.client.post(self._url, payload, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['tipo_intervencion'], 'llamada')
