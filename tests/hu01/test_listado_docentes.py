"""
Tests para GET /api/v1/usuarios/docentes/ — Listado de docentes
"""
from django.test import TestCase
from rest_framework.test import APIClient
from at360.adapters.db.usuarios.models import UsuarioORM


class TestDocenteListView(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.admin = UsuarioORM.objects.create_user(
            username='admin@ied.co',
            email='admin@ied.co',
            password='Admin1234!',
            rol='AdminTI',
            nivel_acceso=5,
            sede_id=1,
        )
        self.client.force_authenticate(user=self.admin)

    def _crear_docentes_en_db(self):
        """Crea 3 docentes de prueba en distintas sedes."""
        docentes = []
        for i, (nombre, sede) in enumerate([
            ('Carlos Profesor', 1),
            ('Lucia Docente', 2),
            ('Pedro Maestro', 3),
        ], start=1):
            d = UsuarioORM.objects.create_user(
                username=f'docente{i}@ied.co',
                email=f'docente{i}@ied.co',
                password='pass123',
                first_name=nombre,
                rol='Docente',
                nivel_acceso=2,
                sede_id=sede,
            )
            docentes.append(d)
        return docentes

    def test_lista_solo_docentes(self):
        """
        Dado que existen usuarios con diferentes roles
        Cuando se consulta GET /api/v1/usuarios/docentes/
        Entonces solo se retornan los que tienen rol='Docente'
        """
        self._crear_docentes_en_db()

        UsuarioORM.objects.create_user(
            username='admin2@ied.co', email='admin2@ied.co',
            password='pass123', rol='AdminTI', nivel_acceso=5, sede_id=1,
        )

        response = self.client.get('/api/v1/usuarios/docentes/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 3)
        for item in response.data:
            self.assertEqual(item['rol'], 'Docente')

    def test_lista_vacia_cuando_no_hay_docentes(self):
        """
        Dado que no existen docentes en el sistema
        Cuando se consulta GET /api/v1/usuarios/docentes/
        Entonces se retorna una lista vacía
        """
        response = self.client.get('/api/v1/usuarios/docentes/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_lista_ordenada_por_nombre(self):
        """
        Dado que existen docentes registrados
        Cuando se consulta GET /api/v1/usuarios/docentes/
        Entonces se retornan ordenados alfabéticamente por first_name
        """
        self._crear_docentes_en_db()
        response = self.client.get('/api/v1/usuarios/docentes/')
        nombres = [item['first_name'] for item in response.data]
        self.assertEqual(nombres, sorted(nombres))

    def test_campos_retornados_contienen_info_esperada(self):
        """
        Dado un docente registrado con datos completos
        Cuando se consulta GET /api/v1/usuarios/docentes/
        Entonces cada item contiene id, email, first_name, rol, nivel_acceso, sede_id
        """
        self._crear_docentes_en_db()
        response = self.client.get('/api/v1/usuarios/docentes/')
        item = response.data[0]

        self.assertIn('id', item)
        self.assertIn('email', item)
        self.assertIn('first_name', item)
        self.assertIn('rol', item)
        self.assertIn('nivel_acceso', item)
        self.assertIn('sede_id', item)
        self.assertEqual(item['email'], 'docente1@ied.co')
        self.assertEqual(item['first_name'], 'Carlos Profesor')
        self.assertEqual(item['rol'], 'Docente')
        self.assertEqual(item['nivel_acceso'], 2)
        self.assertEqual(item['sede_id'], 1)

    def test_sin_autenticacion_recibe_401(self):
        """
        Dado que el usuario no está autenticado
        Cuando se consulta GET /api/v1/usuarios/docentes/
        Entonces se retorna 401 Unauthorized
        """
        client_anonimo = APIClient()
        response = client_anonimo.get('/api/v1/usuarios/docentes/')
        self.assertEqual(response.status_code, 401)
