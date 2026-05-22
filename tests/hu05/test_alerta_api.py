"""
Tests de aceptación HU-05 — Registro de Alerta en Módulo SED
Cubren los escenarios de Taiga contra Neon PostgreSQL real.
"""

import unittest

from django.test import TestCase
from rest_framework.test import APIClient

from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.seguimientos.models import SeguimientoORM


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


# ---------------------------------------------------------------------------
# GET /api/v1/alertas/{id}/  —  P-12 Detalle de alerta + bitácora
# ---------------------------------------------------------------------------

class TestHU05AlertaDetailView(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password='Coord1234!', rol='Coordinador', nivel_acceso=3, sede_id=1,
        )
        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password='Doc1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self.otro_docente = UsuarioORM.objects.create_user(
            username='otro@ied.co', email='otro@ied.co',
            password='Otro1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self.padre = UsuarioORM.objects.create_user(
            username='padre@gmail.com', email='padre@gmail.com',
            password='Padre1234!', rol='Padre', nivel_acceso=1, sede_id=1,
        )

        self.alerta = AlertaORM.objects.create(
            modulo='MOD-01', estado='en_seguimiento', nivel_riesgo='critico',
            descripcion='Señales de abuso físico en el aula.',
            estudiante_id=42, docente_id=self.docente.pk,
        )
        SeguimientoORM.objects.create(
            alerta_id=self.alerta.pk, actor_id=self.coordinador.pk,
            tipo_intervencion='llamada', observaciones='Se contactó a la familia.',
        )

    def _url(self):
        return f'/api/v1/alertas/{self.alerta.pk}/'

    def test_coordinador_obtiene_detalle_con_seguimientos(self):
        """
        Coordinador obtiene todos los campos + lista de seguimientos (bitácora).
        """
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.get(self._url())

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['id'], self.alerta.pk)
        self.assertIn('descripcion', data)
        self.assertIn('checklist_sed', data)
        self.assertEqual(len(data['seguimientos']), 1)
        self.assertEqual(data['seguimientos'][0]['tipo_intervencion'], 'llamada')

    def test_docente_obtiene_detalle_de_su_propia_alerta(self):
        """
        Docente puede consultar el detalle de una alerta que él mismo registró.
        """
        self.client.force_authenticate(user=self.docente)

        response = self.client.get(self._url())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['docente_id'], self.docente.pk)

    def test_docente_no_puede_ver_alerta_ajena(self):
        """
        Docente recibe 403 si intenta consultar una alerta registrada por otro docente.
        """
        self.client.force_authenticate(user=self.otro_docente)

        response = self.client.get(self._url())

        self.assertEqual(response.status_code, 403)

    def test_padre_no_puede_usar_este_endpoint(self):
        """
        Padre (nivel_acceso=1) recibe 403; usa /historial/ para su vista.
        """
        self.client.force_authenticate(user=self.padre)

        response = self.client.get(self._url())

        self.assertEqual(response.status_code, 403)

    def test_alerta_inexistente_devuelve_404(self):
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.get('/api/v1/alertas/99999/')

        self.assertEqual(response.status_code, 404)

    def test_sin_autenticacion_devuelve_401(self):
        response = self.client.get(self._url())
        self.assertEqual(response.status_code, 401)


# ---------------------------------------------------------------------------
# POST /api/v1/alertas/{id}/remitir/  —  P-12 Aprobar para despacho
# ---------------------------------------------------------------------------

class TestHU05RemitirAlertaView(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password='Coord1234!', rol='Coordinador', nivel_acceso=3, sede_id=1,
        )
        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password='Doc1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )

        self.alerta_activa = AlertaORM.objects.create(
            modulo='MOD-03', estado='activa', nivel_riesgo='critico',
            descripcion='Conducta suicida detectada.',
            estudiante_id=55, docente_id=self.docente.pk,
        )
        self.alerta_seguimiento = AlertaORM.objects.create(
            modulo='MOD-01', estado='en_seguimiento', nivel_riesgo='alto',
            descripcion='En proceso de seguimiento.',
            estudiante_id=56, docente_id=self.docente.pk,
        )
        self.alerta_ya_remitida = AlertaORM.objects.create(
            modulo='MOD-02', estado='remitida', nivel_riesgo='alto',
            descripcion='Ya fue remitida antes.',
            estudiante_id=57, docente_id=self.docente.pk,
        )
        self.alerta_cerrada = AlertaORM.objects.create(
            modulo='MOD-04', estado='cerrada', nivel_riesgo='medio',
            descripcion='Caso cerrado.',
            estudiante_id=58, docente_id=self.docente.pk,
        )

    def _url(self, alerta_id):
        return f'/api/v1/alertas/{alerta_id}/remitir/'

    def test_coordinador_remite_alerta_activa_exitosamente(self):
        """
        Coordinador puede remitir una alerta activa para despacho a orientación.
        """
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.post(self._url(self.alerta_activa.pk))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['estado'], 'remitida')

    def test_estado_persiste_como_remitida_en_db(self):
        self.client.force_authenticate(user=self.coordinador)

        self.client.post(self._url(self.alerta_seguimiento.pk))

        self.alerta_seguimiento.refresh_from_db()
        self.assertEqual(self.alerta_seguimiento.estado, 'remitida')

    def test_docente_no_puede_remitir(self):
        """
        Docente (nivel_acceso=2) recibe 403. Remitir es acción del Coordinador.
        """
        self.client.force_authenticate(user=self.docente)

        response = self.client.post(self._url(self.alerta_activa.pk))

        self.assertEqual(response.status_code, 403)

    def test_alerta_ya_remitida_devuelve_400(self):
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.post(self._url(self.alerta_ya_remitida.pk))

        self.assertEqual(response.status_code, 400)
        self.assertIn('detail', response.json())

    def test_alerta_cerrada_no_puede_remitirse(self):
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.post(self._url(self.alerta_cerrada.pk))

        self.assertEqual(response.status_code, 400)

    def test_alerta_inexistente_devuelve_404(self):
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.post(self._url(99999))

        self.assertEqual(response.status_code, 404)

    def test_sin_autenticacion_devuelve_401(self):
        response = self.client.post(self._url(self.alerta_activa.pk))
        self.assertEqual(response.status_code, 401)


# ---------------------------------------------------------------------------
# GET /api/v1/alertas/  —  P-12 Lista de alertas activas (permisos)
# ---------------------------------------------------------------------------

class TestHU05ListaAlertasPermisos(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password='Coord1234!', rol='Coordinador', nivel_acceso=3, sede_id=1,
        )
        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password='Doc1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self.padre = UsuarioORM.objects.create_user(
            username='padre@gmail.com', email='padre@gmail.com',
            password='Padre1234!', rol='Padre', nivel_acceso=1, sede_id=1,
        )

        AlertaORM.objects.create(
            modulo='MOD-01', estado='activa', nivel_riesgo='critico',
            descripcion='Primera alerta activa de prueba.',
            estudiante_id=10, docente_id=self.docente.pk,
        )
        AlertaORM.objects.create(
            modulo='MOD-05', estado='activa', nivel_riesgo='medio',
            descripcion='Segunda alerta activa de prueba.',
            estudiante_id=11, docente_id=self.docente.pk,
        )

        self._url = '/api/v1/alertas/'

    def test_coordinador_obtiene_lista_200(self):
        """
        Dado que el Coordinador está autenticado
        Cuando GET /api/v1/alertas/
        Entonces recibe 200 y una lista con 2 elementos.
        """
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.get(self._url)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 2)

    def test_lista_ordenada_por_criticidad(self):
        """
        Dado que existen alertas con nivel_riesgo 'critico' y 'medio'
        Cuando el Coordinador consulta GET /api/v1/alertas/
        Entonces el primer elemento tiene nivel_riesgo='critico'.
        """
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.get(self._url)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data[0]['nivel_riesgo'], 'critico')

    def test_docente_no_puede_ver_lista(self):
        """
        Dado que el Docente (nivel_acceso=2) intenta consultar la lista
        Cuando GET /api/v1/alertas/
        Entonces recibe 403.
        """
        self.client.force_authenticate(user=self.docente)

        response = self.client.get(self._url)

        self.assertEqual(response.status_code, 403)

    def test_padre_no_puede_ver_lista(self):
        """
        Dado que el Padre (nivel_acceso=1) intenta consultar la lista
        Cuando GET /api/v1/alertas/
        Entonces recibe 403.
        """
        self.client.force_authenticate(user=self.padre)

        response = self.client.get(self._url)

        self.assertEqual(response.status_code, 403)

    def test_sin_autenticacion_devuelve_401(self):
        """
        Sin token JWT, el endpoint devuelve 401.
        """
        response = self.client.get(self._url)

        self.assertEqual(response.status_code, 401)

    def test_lista_excluye_alertas_cerradas(self):
        """
        Dado que una alerta está en estado 'cerrada'
        Cuando el Coordinador consulta GET /api/v1/alertas/
        Entonces esa alerta no aparece en el resultado.
        """
        AlertaORM.objects.filter(nivel_riesgo='medio').update(estado='cerrada')
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.get(self._url)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        estados = [a['estado'] for a in data]
        self.assertNotIn('cerrada', estados)
        self.assertEqual(len(data), 1)
