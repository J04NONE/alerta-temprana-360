from datetime import datetime, timezone
from django.test import TestCase
from django.urls import reverse
from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM


class TestParentLinksWebView(TestCase):

    def setUp(self):
        self.admin = UsuarioORM.objects.create_user(
            username='admin@ied.co', email='admin@ied.co',
            password='pass123', rol='AdminTI', nivel_acceso=5, sede_id=1,
        )
        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co', email='coord@ied.co',
            password='pass123', rol='Coordinador', nivel_acceso=3, sede_id=1,
        )
        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password='pass123', rol='Docente', nivel_acceso=2, sede_id=1,
        )
        self.padre = UsuarioORM.objects.create_user(
            username='padre@mail.com', email='padre@mail.com',
            password='pass123', rol='Padre', nivel_acceso=1, sede_id=1,
        )
        self.estudiante = UsuarioORM.objects.create_user(
            username='est@ied.co', email='est@ied.co',
            password='pass123', rol='Estudiante', nivel_acceso=1, sede_id=1,
        )
        VinculoPadreEstudianteORM.objects.create(
            padre_id=self.padre.pk, estudiante_id=self.estudiante.pk,
            vinculado_en=datetime.now(tz=timezone.utc), activo=True,
        )

    def _login(self, user):
        self.client.login(username=user.email, password='pass123')

    def test_url_resuelve(self):
        url = reverse('parent-links-management')
        self.assertEqual(url, '/vinculos/padres/')

    def test_coordinador_puede_ver_pagina(self):
        self._login(self.coordinador)
        response = self.client.get(reverse('parent-links-management'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Gestion de Vinculos')

    def test_docente_redirigido_a_login(self):
        self._login(self.docente)
        response = self.client.get(reverse('parent-links-management'))
        self.assertEqual(response.status_code, 302)

    def test_padre_redirigido_a_login(self):
        self._login(self.padre)
        response = self.client.get(reverse('parent-links-management'))
        self.assertEqual(response.status_code, 302)

    def test_admin_puede_ver_pagina(self):
        self._login(self.admin)
        response = self.client.get(reverse('parent-links-management'))
        self.assertEqual(response.status_code, 200)

    def test_contexto_incluye_vinculos(self):
        self._login(self.coordinador)
        response = self.client.get(reverse('parent-links-management'))
        self.assertIn('vinculos', response.context)
        vinculos = response.context['vinculos']
        self.assertEqual(len(vinculos), 1)
        self.assertEqual(vinculos[0]['padre_id'], self.padre.pk)

    def test_sin_autenticacion_redirige(self):
        response = self.client.get(reverse('parent-links-management'))
        self.assertEqual(response.status_code, 302)
