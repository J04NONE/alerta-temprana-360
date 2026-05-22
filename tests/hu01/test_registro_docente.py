from django.test import TestCase
from rest_framework.test import APIClient
from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM


class TestHU01RegistroDocente(TestCase):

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

    def test_registro_exitoso_crea_cuenta_nivel2(self):
        """
        Dado que el Administrador esta autenticado
        Cuando registra un Docente con correo, sede y rol
        Entonces el sistema crea la cuenta con Nivel 2 de acceso vinculado a esa sede
        """
        response = self.client.post('/api/v1/usuarios/', {
            'correo': 'docente.nuevo@ied.co',
            'nombre_completo': 'Pedro Maestro',
            'sede_id': 1,
        }, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['correo'], 'docente.nuevo@ied.co')
        self.assertEqual(response.data['rol'], 'Docente')
        self.assertEqual(response.data['nivel_acceso'], 2)

    def test_registro_exitoso_persiste_en_db_con_sede(self):
        """
        Y el Docente puede autenticarse y ver solo los estudiantes de su sede
        (verifica persistencia y sede correcta en DB)
        """
        self.client.post('/api/v1/usuarios/', {
            'correo': 'docente.persistido@ied.co',
            'nombre_completo': 'Lucia Profesora',
            'sede_id': 3,
        }, format='json')

        docente = UsuarioORM.objects.get(email='docente.persistido@ied.co')
        self.assertEqual(docente.nivel_acceso, 2)
        self.assertEqual(docente.sede_id, 3)
        self.assertEqual(docente.rol, 'Docente')

    def test_registro_exitoso_genera_log_auditoria(self):
        """
        Y se genera un log de auditoria con el evento de creacion
        """
        self.client.post('/api/v1/usuarios/', {
            'correo': 'docente.auditado@ied.co',
            'nombre_completo': 'Carlos Docente',
            'sede_id': 2,
        }, format='json')

        log = LogAuditoriaORM.objects.get(evento='DOCENTE_CREADO')
        self.assertEqual(log.actor_correo, self.admin.email)
        self.assertEqual(log.detalle['correo'], 'docente.auditado@ied.co')
        self.assertEqual(log.detalle['sede_id'], 2)

    def test_rechazo_correo_duplicado_mensaje_exacto(self):
        """
        Dado que ya existe un Docente con ese correo
        Cuando el Admin intenta registrar otro con el mismo correo
        Entonces el sistema rechaza con el mensaje exacto y no crea duplicado
        """
        UsuarioORM.objects.create_user(
            username='existente@ied.co',
            email='existente@ied.co',
            password='pass123',
            rol='Docente',
            nivel_acceso=2,
            sede_id=1,
        )

        response = self.client.post('/api/v1/usuarios/', {
            'correo': 'existente@ied.co',
            'nombre_completo': 'Duplicado Intento',
            'sede_id': 1,
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data['detail'], 'El correo ya está registrado en el sistema')
        self.assertEqual(UsuarioORM.objects.filter(email='existente@ied.co').count(), 1)

    def test_no_admin_recibe_403_forbidden(self):
        """
        Solo el Administrador de TI puede registrar docentes — otros roles reciben 403
        """
        client_sin_permiso = APIClient()
        docente_sin_permiso = UsuarioORM.objects.create_user(
            username='docente@ied.co',
            email='docente@ied.co',
            password='pass123',
            rol='Docente',
            nivel_acceso=2,
            sede_id=1,
        )
        client_sin_permiso.force_authenticate(user=docente_sin_permiso)

        response = client_sin_permiso.post('/api/v1/usuarios/', {
            'correo': 'nuevo@ied.co',
            'nombre_completo': 'Nuevo Intento',
            'sede_id': 1,
        }, format='json')

        self.assertEqual(response.status_code, 403)
