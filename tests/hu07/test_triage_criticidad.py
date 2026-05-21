"""
Tests de aceptación HU-07 — Triage Automático de Criticidad
T-07.2 QA: orden de criticidad en dashboard + indicadores correctos
"""

from django.test import TestCase
from rest_framework.test import APIClient

from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM


def _crear_alerta(modulo, estado='activa'):
    return AlertaORM.objects.create(
        modulo=modulo,
        estado=estado,
        nivel_riesgo={'MOD-01': 'critico', 'MOD-02': 'alto', 'MOD-03': 'critico',
                      'MOD-04': 'alto', 'MOD-05': 'medio', 'MOD-06': 'medio'}[modulo],
        descripcion='Test',
        estudiante_id=1,
        docente_id=1,
    )


class TestTriageAsignacionNivelRiesgo(TestCase):
    """Verifica que TRIAGE_MAP asigna el nivel correcto al crear cada módulo."""

    def setUp(self):
        self.client = APIClient()
        self.docente = UsuarioORM.objects.create_user(
            username='docente@ied.co', email='docente@ied.co',
            password='Docente1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self._url = '/api/v1/alertas/registrar/'
        self._base = {
            'descripcion': 'Test triage', 'estudiante_id': 1,
            'fecha_incidente': '2026-05-21T10:00:00Z', 'estado_nna': 'estable',
        }

    def _registrar(self, modulo):
        self.client.force_authenticate(user=self.docente)
        r = self.client.post(self._url, {**self._base, 'modulo': modulo}, format='json')
        self.assertEqual(r.status_code, 201)
        return r.json()

    def test_mod01_abuso_es_critico(self):
        self.assertEqual(self._registrar('MOD-01')['nivel_riesgo'], 'critico')

    def test_mod02_accidentalidad_es_alto(self):
        self.assertEqual(self._registrar('MOD-02')['nivel_riesgo'], 'alto')

    def test_mod03_conducta_suicida_es_critico(self):
        self.assertEqual(self._registrar('MOD-03')['nivel_riesgo'], 'critico')

    def test_mod04_spa_es_alto(self):
        self.assertEqual(self._registrar('MOD-04')['nivel_riesgo'], 'alto')

    def test_mod05_maternidad_es_medio(self):
        self.assertEqual(self._registrar('MOD-05')['nivel_riesgo'], 'medio')

    def test_mod06_aprendizaje_es_medio(self):
        self.assertEqual(self._registrar('MOD-06')['nivel_riesgo'], 'medio')


class TestDashboardOrdenCriticidad(TestCase):
    """
    Gherkin: alertas aparecen ordenadas Críticas primero, luego Altas, luego Medias.
    Endpoint: GET /api/v1/alertas/
    """

    def setUp(self):
        self.client = APIClient()
        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password='Coord1234!', rol='Coordinador', nivel_acceso=3, sede_id=1,
        )
        self.docente = UsuarioORM.objects.create_user(
            username='docente@ied.co', email='docente@ied.co',
            password='Docente1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self._url = '/api/v1/alertas/'

    def test_alertas_ordenadas_critico_alto_medio(self):
        """
        Dado que existen alertas de distinta criticidad
        Cuando el Coordinador abre el dashboard
        Entonces aparecen ordenadas: Críticas primero, luego Altas, luego Medias.
        """
        _crear_alerta('MOD-05')  # medio
        _crear_alerta('MOD-02')  # alto
        _crear_alerta('MOD-03')  # critico

        self.client.force_authenticate(user=self.coordinador)
        r = self.client.get(self._url)

        self.assertEqual(r.status_code, 200)
        niveles = [a['nivel_riesgo'] for a in r.json()]
        self.assertEqual(niveles[0], 'critico')
        self.assertEqual(niveles[1], 'alto')
        self.assertEqual(niveles[2], 'medio')

    def test_solo_alertas_activas_y_en_seguimiento_aparecen(self):
        """Alertas cerradas o remitidas NO deben aparecer en el dashboard."""
        _crear_alerta('MOD-01', estado='activa')
        _crear_alerta('MOD-01', estado='cerrada')
        _crear_alerta('MOD-03', estado='remitida')
        _crear_alerta('MOD-02', estado='en_seguimiento')

        self.client.force_authenticate(user=self.coordinador)
        r = self.client.get(self._url)

        self.assertEqual(r.status_code, 200)
        estados = {a['estado'] for a in r.json()}
        self.assertNotIn('cerrada', estados)
        self.assertNotIn('remitida', estados)
        self.assertEqual(len(r.json()), 2)

    def test_multiples_criticas_ordenadas_por_timestamp(self):
        """Cuando hay varias alertas críticas, se ordenan por antigüedad (más vieja primero)."""
        a1 = _crear_alerta('MOD-01')
        a2 = _crear_alerta('MOD-03')

        self.client.force_authenticate(user=self.coordinador)
        r = self.client.get(self._url)

        self.assertEqual(r.status_code, 200)
        ids = [a['id'] for a in r.json()]
        self.assertEqual(ids[0], a1.id)
        self.assertEqual(ids[1], a2.id)

    def test_docente_no_puede_acceder_al_listado(self):
        """Un Docente (nivel_acceso=2) recibe 403 al intentar acceder al listado."""
        self.client.force_authenticate(user=self.docente)
        r = self.client.get(self._url)
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_devuelve_401(self):
        r = self.client.get(self._url)
        self.assertEqual(r.status_code, 401)

    def test_lista_vacia_cuando_no_hay_alertas_activas(self):
        """Sin alertas activas, el endpoint devuelve lista vacía (no error)."""
        self.client.force_authenticate(user=self.coordinador)
        r = self.client.get(self._url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_respuesta_incluye_campos_clave_para_dashboard(self):
        """La respuesta debe incluir módulo, nivel_riesgo, estado y estudiante_id."""
        _crear_alerta('MOD-01')
        self.client.force_authenticate(user=self.coordinador)
        r = self.client.get(self._url)
        alerta = r.json()[0]
        for campo in ('id', 'modulo', 'nivel_riesgo', 'estado', 'estudiante_id', 'timestamp'):
            self.assertIn(campo, alerta)
