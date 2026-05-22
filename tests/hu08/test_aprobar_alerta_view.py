from django.test import TestCase, override_settings
from django.test.client import Client

from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM


class TestAprobarAlertaViewSinAuth(TestCase):

    def test_sin_auth_redirige_login(self):
        response = Client().get('/alertas/1/aprobar/')
        self.assertIn(response.status_code, (302, 401))


@override_settings(STORAGES={'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class TestAprobarAlertaView(TestCase):

    def setUp(self):
        self.client = Client()
        self.pwd = 'testpass123'

        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password=self.pwd, rol='Coordinador', nivel_acceso=3, sede_id=1,
        )

        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password=self.pwd, rol='Docente', nivel_acceso=2, sede_id=1,
        )

        self.alerta_completa = AlertaORM.objects.create(
            modulo='MOD-01', estado='activa', nivel_riesgo='critico',
            descripcion='Incidente en aula de clase.',
            estudiante_id=10, docente_id=self.docente.pk,
            fecha_incidente='2026-05-20T10:00:00Z',
            estado_nna='alterado',
            registro_acciones='Se contactó a la coordinación.',
            testigos_evidencias='Otro docente presente.',
            checklist_sed={
                'descripcion': 'Incidente en aula de clase.',
                'fecha_incidente': '2026-05-20T10:00:00Z',
                'estado_nna': 'alterado',
            },
        )

        self.alerta_sin_checklist = AlertaORM.objects.create(
            modulo='MOD-02', estado='activa', nivel_riesgo='alto',
            descripcion='Accidente en el patio.',
            estudiante_id=11, docente_id=self.docente.pk,
            fecha_incidente=None,
            estado_nna=None,
            registro_acciones=None,
            checklist_sed=None,
        )

        self.alerta_validada = AlertaORM.objects.create(
            modulo='MOD-03', estado='validada', nivel_riesgo='critico',
            descripcion='Conducta de riesgo.',
            estudiante_id=12, docente_id=self.docente.pk,
            checklist_sed={
                'descripcion': 'Conducta de riesgo.',
                'fecha_incidente': '2026-05-19T08:00:00Z',
                'estado_nna': 'riesgo_inminente',
            },
        )

        self.alerta_cerrada = AlertaORM.objects.create(
            modulo='MOD-04', estado='cerrada', nivel_riesgo='medio',
            descripcion='Caso cerrado.',
            estudiante_id=13, docente_id=self.docente.pk,
            checklist_sed={
                'descripcion': 'Caso cerrado.',
                'fecha_incidente': '2026-05-18T08:00:00Z',
                'estado_nna': 'estable',
            },
        )

    def _url(self, alerta_id):
        return f'/alertas/{alerta_id}/aprobar/'

    def test_coordinador_ve_pagina_200(self):
        self.client.login(username='coord@ied.co', password=self.pwd)
        response = self.client.get(self._url(self.alerta_completa.pk))
        self.assertEqual(response.status_code, 200)

    def test_coordinador_ve_datos_alerta(self):
        self.client.login(username='coord@ied.co', password=self.pwd)
        response = self.client.get(self._url(self.alerta_completa.pk))
        self.assertContains(response, 'Incidente en aula de clase.')
        self.assertContains(response, 'MOD-01')
        self.assertContains(response, 'critico')
        self.assertContains(response, 'Estudiante #10')

    def test_coordinador_ve_checklist_completo(self):
        self.client.login(username='coord@ied.co', password=self.pwd)
        response = self.client.get(self._url(self.alerta_completa.pk))
        self.assertContains(response, 'Completo')
        self.assertContains(response, 'Aprobar para despacho')
        self.assertNotContains(response, 'btn-primary" disabled')

    def test_coordinador_ve_checklist_incompleto_bloquea(self):
        self.client.login(username='coord@ied.co', password=self.pwd)
        response = self.client.get(self._url(self.alerta_sin_checklist.pk))
        self.assertContains(response, 'Incompleto')
        self.assertContains(response, 'Checklist incompleto')

    def test_alerta_validada_muestra_mensaje(self):
        self.client.login(username='coord@ied.co', password=self.pwd)
        response = self.client.get(self._url(self.alerta_validada.pk))
        self.assertContains(response, 'Alerta ya validada')

    def test_alerta_cerrada_muestra_mensaje(self):
        self.client.login(username='coord@ied.co', password=self.pwd)
        response = self.client.get(self._url(self.alerta_cerrada.pk))
        self.assertContains(response, 'Alerta cerrada')

    def test_docente_redirigido_a_detalle(self):
        self.client.login(username='doc@ied.co', password=self.pwd)
        response = self.client.get(self._url(self.alerta_completa.pk))
        self.assertIn(response.status_code, (302, 403))

    def test_alerta_inexistente_404(self):
        self.client.login(username='coord@ied.co', password=self.pwd)
        response = self.client.get(self._url(9999))
        self.assertEqual(response.status_code, 404)
