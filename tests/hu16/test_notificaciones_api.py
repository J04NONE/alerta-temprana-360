from secrets import token_hex

from django.test import TestCase
from rest_framework.test import APIClient

from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.notificaciones.models import NotificacionORM


def _fake_pwd():
    return token_hex(8)

LIST_URL = '/api/v1/notificaciones/'


class TestNotificacionesSinAuth(TestCase):

    def test_listar_sin_token_devuelve_401(self):
        response = APIClient().get(LIST_URL)
        self.assertEqual(response.status_code, 401)

    def test_leer_sin_token_devuelve_401(self):
        response = APIClient().post(LIST_URL + '1/leer/')
        self.assertEqual(response.status_code, 401)

    def test_marcar_todas_sin_token_devuelve_401(self):
        response = APIClient().post(LIST_URL + 'marcar-todas-leidas/')
        self.assertEqual(response.status_code, 401)


class TestNotificacionesConAuth(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password=_fake_pwd(), rol='Docente', nivel_acceso=2, sede_id=1,
        )

        self.estudiante = UsuarioORM.objects.create_user(
            username='est@ied.co', email='est@ied.co',
            password=_fake_pwd(), rol='Estudiante', nivel_acceso=1, sede_id=1,
        )

        for i in range(3):
            NotificacionORM.objects.create(
                actor_id=self.docente.pk,
                tipo='nueva_alerta',
                titulo=f'Alerta activada #{i + 1}',
                mensaje=f'Descripcion de la alerta {i + 1}',
                link=f'/alertas/{i + 1}/',
                leida=(i == 0),
            )
        NotificacionORM.objects.create(
            actor_id=self.docente.pk,
            tipo='caso_escalado',
            titulo='Caso escalado a coordinacion',
            link='/alertas/4/',
            leida=False,
        )
        NotificacionORM.objects.create(
            actor_id=self.docente.pk,
            tipo='confirmacion_requerida',
            titulo='Confirma tu grupo',
            mensaje='Tienes estudiantes pendientes de confirmacion',
            leida=False,
        )
        # Notificacion para otro actor (no debe filtrarse)
        NotificacionORM.objects.create(
            actor_id=9999,
            tipo='revocacion_acceso',
            titulo='Acceso revocado',
            leida=False,
        )

    def test_listar_devuelve_200(self):
        self.client.force_authenticate(user=self.docente)
        response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, 200)

    def test_listar_incluye_notificaciones_y_no_leidas(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(LIST_URL).json()
        self.assertIn('notificaciones', data)
        self.assertIn('no_leidas', data)

    def test_listar_solo_notificaciones_del_actor(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(LIST_URL).json()
        notif_actor_9999 = [n for n in data['notificaciones'] if n.get('titulo') == 'Acceso revocado']
        self.assertEqual(len(notif_actor_9999), 0)

    def test_conteo_no_leidas(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(LIST_URL).json()
        self.assertEqual(data['no_leidas'], 4)

    def test_filtro_solo_no_leidas(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(LIST_URL + '?solo_no_leidas=true').json()
        for n in data['notificaciones']:
            self.assertFalse(n['leida'])

    def test_filtro_por_tipo(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(LIST_URL + '?tipo=caso_escalado').json()
        for n in data['notificaciones']:
            self.assertEqual(n['tipo'], 'caso_escalado')

    def test_marcar_como_leida(self):
        self.client.force_authenticate(user=self.docente)
        notif = NotificacionORM.objects.filter(actor_id=self.docente.pk, leida=False).first()
        self.assertIsNotNone(notif)

        response = self.client.post(f'{LIST_URL}{notif.pk}/leer/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['ok'])

        notif.refresh_from_db()
        self.assertTrue(notif.leida)

    def test_marcar_todas_como_leidas(self):
        self.client.force_authenticate(user=self.docente)
        response = self.client.post(LIST_URL + 'marcar-todas-leidas/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['ok'])
        self.assertGreater(data['actualizadas'], 0)

        no_leidas = NotificacionORM.objects.filter(actor_id=self.docente.pk, leida=False).count()
        self.assertEqual(no_leidas, 0)

    def test_estructura_notificacion(self):
        self.client.force_authenticate(user=self.docente)
        data = self.client.get(LIST_URL).json()
        n = data['notificaciones'][0]
        self.assertIn('id', n)
        self.assertIn('tipo', n)
        self.assertIn('titulo', n)
        self.assertIn('mensaje', n)
        self.assertIn('link', n)
        self.assertIn('leida', n)
        self.assertIn('timestamp', n)

    def test_estudiante_recibe_403(self):
        self.client.force_authenticate(user=self.estudiante)
        response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, 403)
