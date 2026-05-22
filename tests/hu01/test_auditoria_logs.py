"""
Tests para GET /api/v1/auditoria/logs/ — Listado de logs de auditoría
"""
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM


class TestAuditoriaLogListView(TestCase):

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

    def _crear_logs_en_db(self):
        """Crea 5 logs de auditoría para pruebas."""
        eventos = [
            ('admin@ied.co', 'DOCENTE_CREADO',      {'correo': 'doc1@ied.co', 'sede_id': 1}),
            ('admin@ied.co', 'DOCENTE_CREADO',      {'correo': 'doc2@ied.co', 'sede_id': 2}),
            ('admin@ied.co', 'RF-01_LOGIN',         {'usuario': 'admin@ied.co'}),
            ('admin@ied.co', 'PADRE_VINCULADO',     {'estudiante_id': 42, 'padre_correo': 'padre@mail.com'}),
            ('admin@ied.co', 'RF-01_ACTUALIZACION', {'usuario': 'doc1@ied.co', 'campo': 'sede_id'}),
        ]
        logs = []
        for actor, evento, detalle in eventos:
            log = LogAuditoriaORM.objects.create(
                actor_correo=actor,
                evento=evento,
                detalle=detalle,
            )
            logs.append(log)
        return logs

    def test_lista_retorna_logs_ordenados(self):
        """
        Dado que existen logs de auditoría registrados
        Cuando se consulta GET /api/v1/auditoria/logs/
        Entonces se retornan ordenados por timestamp descendente
        """
        self._crear_logs_en_db()
        response = self.client.get('/api/v1/auditoria/logs/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 5)
        timestamps = [item['timestamp'] for item in response.data]
        self.assertEqual(timestamps, sorted(timestamps, reverse=True))

    def test_filtro_modulo_rf01(self):
        """
        Dado que existen logs con eventos RF-01 y otros
        Cuando se consulta GET /api/v1/auditoria/logs/?modulo=RF-01
        Entonces solo se retornan los logs cuyo evento contiene "RF-01"
        """
        self._crear_logs_en_db()
        response = self.client.get('/api/v1/auditoria/logs/', {'modulo': 'RF-01'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        for item in response.data:
            self.assertIn('RF-01', item['evento'])

    def test_filtro_modulo_docente_creado(self):
        """
        Dado que existen logs con evento DOCENTE_CREADO
        Cuando se consulta GET /api/v1/auditoria/logs/?modulo=DOCENTE_CREADO
        Entonces solo se retornan los logs con ese evento
        """
        self._crear_logs_en_db()
        response = self.client.get('/api/v1/auditoria/logs/', {'modulo': 'DOCENTE_CREADO'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)

    def test_campos_retornados(self):
        """
        Dado un log de auditoría registrado
        Cuando se consulta GET /api/v1/auditoria/logs/
        Entonces cada item contiene id, actor_correo, evento, detalle, timestamp
        """
        self._crear_logs_en_db()
        response = self.client.get('/api/v1/auditoria/logs/')
        item = response.data[0]

        self.assertIn('id', item)
        self.assertIn('actor_correo', item)
        self.assertIn('evento', item)
        self.assertIn('detalle', item)
        self.assertIn('timestamp', item)
        self.assertEqual(item['actor_correo'], 'admin@ied.co')

    def test_lista_vacia_cuando_no_hay_logs(self):
        """
        Dado que no existen logs de auditoría
        Cuando se consulta GET /api/v1/auditoria/logs/
        Entonces se retorna una lista vacía
        """
        response = self.client.get('/api/v1/auditoria/logs/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_sin_autenticacion_recibe_401(self):
        """
        Dado que el usuario no está autenticado
        Cuando se consulta GET /api/v1/auditoria/logs/
        Entonces se retorna 401 Unauthorized
        """
        client_anonimo = APIClient()
        response = client_anonimo.get('/api/v1/auditoria/logs/')
        self.assertEqual(response.status_code, 401)

    def test_log_con_detalle_json_completo(self):
        """
        Dado un log con detalle JSON
        Cuando se consulta GET /api/v1/auditoria/logs/
        Entonces el detalle se retorna como objeto JSON, no como string
        """
        self._crear_logs_en_db()
        response = self.client.get('/api/v1/auditoria/logs/', {'modulo': 'DOCENTE_CREADO'})
        item = response.data[0]
        self.assertIsInstance(item['detalle'], dict)
        self.assertIn('correo', item['detalle'])
