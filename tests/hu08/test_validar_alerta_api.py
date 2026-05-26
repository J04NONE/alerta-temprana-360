from django.test import TestCase
from rest_framework.test import APIClient
from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM

PIN_CORRECTO = 'Demo1234!'


class TestValidarAlertaAPI(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password=PIN_CORRECTO, rol='Coordinador', nivel_acceso=3, sede_id=1,
        )
        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password='otrapass', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self.alerta = AlertaORM.objects.create(
            modulo='MOD-01', estado='activa', nivel_riesgo='critico',
            descripcion='Alerta critica de prueba.',
            estudiante_id=999, docente_id=self.docente.pk,
        )

    def _url(self, alerta_id=None):
        aid = alerta_id or self.alerta.pk
        return f'/api/v1/alertas/{aid}/validar/'

    def test_sin_auth_devuelve_401(self):
        response = self.client.post(self._url(), {'pin': PIN_CORRECTO})
        self.assertEqual(response.status_code, 401)

    def test_docente_recibe_403(self):
        self.client.force_authenticate(user=self.docente)
        response = self.client.post(self._url(), {'pin': 'otrapass'})
        self.assertEqual(response.status_code, 403)

    def test_coordinador_sin_pin_devuelve_400(self):
        self.client.force_authenticate(user=self.coordinador)
        response = self.client.post(self._url(), {})
        self.assertEqual(response.status_code, 400)
        self.assertIn('PIN', response.json().get('detail', ''))

    def test_coordinador_pin_incorrecto_devuelve_403(self):
        self.client.force_authenticate(user=self.coordinador)
        response = self.client.post(self._url(), {'pin': 'wrongpin'})
        self.assertEqual(response.status_code, 403)
        self.assertIn('incorrecto', response.json().get('detail', '').lower())

    def test_coordinador_valida_alerta_con_pin_correcto(self):
        self.client.force_authenticate(user=self.coordinador)
        response = self.client.post(self._url(), {'pin': PIN_CORRECTO})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('exito'))
        self.assertIn('hash_sha256', data)
        self.assertEqual(len(data['hash_sha256']), 64)

    def test_alerta_ya_validada_devuelve_error(self):
        self.client.force_authenticate(user=self.coordinador)
        self.client.post(self._url(), {'pin': PIN_CORRECTO})
        response = self.client.post(self._url(), {'pin': PIN_CORRECTO})
        self.assertEqual(response.status_code, 400)

    def test_alerta_inexistente_devuelve_error(self):
        self.client.force_authenticate(user=self.coordinador)
        response = self.client.post(self._url(alerta_id=99999), {'pin': PIN_CORRECTO})
        self.assertEqual(response.status_code, 400)

    def test_alerta_cerrada_no_se_puede_validar(self):
        cerrada = AlertaORM.objects.create(
            modulo='MOD-02', estado='cerrada', nivel_riesgo='alto',
            descripcion='Cerrada.',
            estudiante_id=999, docente_id=self.docente.pk,
        )
        self.client.force_authenticate(user=self.coordinador)
        response = self.client.post(self._url(alerta_id=cerrada.pk), {'pin': PIN_CORRECTO})
        self.assertEqual(response.status_code, 400)

    def test_validacion_genera_log_auditoria(self):
        from at360.adapters.db.usuarios.models import LogAuditoriaORM
        self.client.force_authenticate(user=self.coordinador)
        self.client.post(self._url(), {'pin': PIN_CORRECTO})
        logs = LogAuditoriaORM.objects.filter(evento='ALERTA_VALIDADA')
        self.assertEqual(logs.count(), 1)
        log = logs.first()
        self.assertEqual(log.actor_correo, 'coord@ied.co')
        self.assertIn('hash_sha256', log.detalle)

    def test_validacion_cambia_estado_alerta(self):
        self.client.force_authenticate(user=self.coordinador)
        self.client.post(self._url(), {'pin': PIN_CORRECTO})
        alerta = AlertaORM.objects.get(pk=self.alerta.pk)
        self.assertEqual(alerta.estado, 'validada')
