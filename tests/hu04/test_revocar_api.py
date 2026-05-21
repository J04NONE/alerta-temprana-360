"""
Tests de aceptación HU-04 — Revocación del Acceso de un Padre de Familia
Cubren los scenarios de Taiga contra Neon PostgreSQL real.
"""

from datetime import datetime, timezone

from django.test import TestCase
from rest_framework.test import APIClient

from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM


class TestHU04RevocarAccesoAPI(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.coordinador = UsuarioORM.objects.create_user(
            username='coord@ied.co',
            email='coord@ied.co',
            password='Coord1234!',
            rol='Coordinador',
            nivel_acceso=3,
            sede_id=1,
        )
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
            is_active=True,
        )
        VinculoPadreEstudianteORM.objects.create(
            padre_id=self.padre.pk,
            estudiante_id=42,
            vinculado_en=datetime.now(tz=timezone.utc),
            activo=True,
        )
        self._url = f'/api/v1/vinculos/revocar/{self.padre.pk}/'
        self._razon_valida = 'El padre solicitó formalmente el retiro del colegio.'

    def test_coordinador_puede_revocar_acceso(self):
        """
        Dado que el Coordinador está autenticado y existe un vínculo activo
        Cuando POST /api/v1/vinculos/revocar/<padre_id>/ con razón válida
        Entonces el vínculo queda inactivo y el padre queda desactivado
        """
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.post(self._url, {'razon': self._razon_valida}, format='json')

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data['activo'])
        self.assertEqual(data['padre_id'], self.padre.pk)

        vinculo = VinculoPadreEstudianteORM.objects.get(padre_id=self.padre.pk)
        self.assertFalse(vinculo.activo)

        self.padre.refresh_from_db()
        self.assertFalse(self.padre.is_active)

    def test_revocacion_registra_auditoria(self):
        """
        Después de revocar, debe existir un registro de auditoría PADRE_ACCESO_REVOCADO.
        """
        self.client.force_authenticate(user=self.coordinador)

        self.client.post(self._url, {'razon': self._razon_valida}, format='json')

        log = LogAuditoriaORM.objects.filter(evento='PADRE_ACCESO_REVOCADO').first()
        self.assertIsNotNone(log)
        self.assertEqual(log.detalle['padre_id'], self.padre.pk)
        self.assertEqual(log.detalle['estudiante_id'], 42)

    def test_razon_demasiado_corta_devuelve_400(self):
        """
        Cuando la razón tiene menos de 20 caracteres, el endpoint devuelve 400.
        """
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.post(self._url, {'razon': 'Muy corta'}, format='json')

        self.assertEqual(response.status_code, 400)

    def test_docente_no_puede_revocar(self):
        """
        Un Docente (nivel_acceso=2) no puede revocar accesos — debe recibir 403.
        """
        self.client.force_authenticate(user=self.docente)

        response = self.client.post(self._url, {'razon': self._razon_valida}, format='json')

        self.assertEqual(response.status_code, 403)

    def test_padre_inexistente_devuelve_404(self):
        """
        Cuando no existe un vínculo activo para ese padre_id, el endpoint devuelve 404.
        """
        self.client.force_authenticate(user=self.coordinador)

        response = self.client.post(
            '/api/v1/vinculos/revocar/99999/',
            {'razon': self._razon_valida},
            format='json',
        )

        self.assertEqual(response.status_code, 404)

    def test_sin_autenticacion_devuelve_401(self):
        """
        Sin token JWT, el endpoint debe devolver 401.
        """
        response = self.client.post(self._url, {'razon': self._razon_valida}, format='json')

        self.assertEqual(response.status_code, 401)
