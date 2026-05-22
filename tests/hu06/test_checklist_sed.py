"""
Tests de dominio y API para HU-06 — Checklist SED (RF-10)
Cubren la validación estructurada del protocolo SED:
  - Fecha y hora del incidente
  - Estado del NNA al momento
  - Testigos / evidencias (opcional)
  - Registro de acciones (opcional)
"""

from datetime import datetime, timezone

from django.test import TestCase
from rest_framework.test import APIClient

from at360.application.use_cases.registrar_alerta import (
    RegistrarAlertaUseCase,
    ChecklistSEDIncompletoError,
)
from at360.application.dtos.alerta_dto import AlertaDTO
from at360.domain.alerta import Alerta
from at360.domain.usuario import Usuario, NivelAcceso, RolUsuario
from at360.ports.repositories import IAlertaRepository
from at360.adapters.db.usuarios.models import UsuarioORM


# ==============================================================================
# Tests de dominio (sin base de datos)
# ==============================================================================

class AlertaRepoEnMemoria(IAlertaRepository):

    def __init__(self):
        self._alertas = []
        self._next_id = 1

    def guardar(self, alerta: Alerta) -> Alerta:
        guardada = Alerta(
            id=self._next_id,
            modulo=alerta.modulo,
            estado=alerta.estado,
            nivel_riesgo=alerta.nivel_riesgo,
            descripcion=alerta.descripcion,
            estudiante_id=alerta.estudiante_id,
            docente_id=alerta.docente_id,
            fecha_incidente=alerta.fecha_incidente,
            estado_nna=alerta.estado_nna,
            testigos_evidencias=alerta.testigos_evidencias,
            registro_acciones=alerta.registro_acciones,
            checklist_sed=alerta.checklist_sed,
            timestamp=datetime.now(tz=timezone.utc),
        )
        self._alertas.append(guardada)
        self._next_id += 1
        return guardada

    def buscar_por_id(self, alerta_id: int) -> Alerta:
        return next(a for a in self._alertas if a.id == alerta_id)

    def listar_por_estudiante(self, estudiante_id: int) -> list:
        return [a for a in self._alertas if a.estudiante_id == estudiante_id]

    def listar_activas_por_criticidad(self) -> list:
        activas = [a for a in self._alertas if a.estado in ('activa',)]
        orden = {'critico': 0, 'alto': 1, 'medio': 2, 'bajo': 3}
        return sorted(activas, key=lambda a: orden.get(a.nivel_riesgo, 99))

    def actualizar_ultimo_seguimiento(self, alerta_id, timestamp): pass

    def actualizar_estado(self, alerta_id: int, nuevo_estado: str) -> Alerta:
        self._alertas = [
            Alerta(
                id=a.id, modulo=a.modulo, estado=nuevo_estado,
                nivel_riesgo=a.nivel_riesgo, descripcion=a.descripcion,
                estudiante_id=a.estudiante_id, docente_id=a.docente_id,
                fecha_incidente=a.fecha_incidente, estado_nna=a.estado_nna,
                testigos_evidencias=a.testigos_evidencias,
                registro_acciones=a.registro_acciones,
                timestamp=a.timestamp,
            ) if a.id == alerta_id else a
            for a in self._alertas
        ]
        return next(a for a in self._alertas if a.id == alerta_id)


_DT = datetime(2025, 6, 1, 14, 30, tzinfo=timezone.utc)


def _docente():
    return Usuario(
        id=1,
        correo='docente@ied.co',
        nombre_completo='Docente Test',
        rol=RolUsuario.DOCENTE,
        sede_id=1,
        nivel_acceso=NivelAcceso.DOCENTE,
    )


def _use_case():
    return RegistrarAlertaUseCase(repo=AlertaRepoEnMemoria())


class TestChecklistSEDCamposObligatorios(TestCase):

    def test_fecha_incidente_faltante_lanza_error(self):
        """El campo fecha_incidente es obligatorio según RF-10."""
        dto = AlertaDTO(
            modulo='MOD-01', descripcion='Test', estudiante_id=1,
            fecha_incidente=None, estado_nna='estable',
        )
        with self.assertRaises(ChecklistSEDIncompletoError) as ctx:
            _use_case().ejecutar(dto, docente=_docente())
        self.assertIn('fecha', str(ctx.exception).lower())

    def test_estado_nna_faltante_lanza_error(self):
        """El campo estado_nna es obligatorio según RF-10."""
        dto = AlertaDTO(
            modulo='MOD-01', descripcion='Test', estudiante_id=1,
            fecha_incidente=_DT, estado_nna=None,
        )
        with self.assertRaises(ChecklistSEDIncompletoError) as ctx:
            _use_case().ejecutar(dto, docente=_docente())
        self.assertIn('estado del nna', str(ctx.exception).lower())

    def test_estado_nna_invalido_lanza_error(self):
        """Solo valores válidos: estable, alterado, riesgo_inminente."""
        dto = AlertaDTO(
            modulo='MOD-01', descripcion='Test', estudiante_id=1,
            fecha_incidente=_DT, estado_nna='invalido',
        )
        with self.assertRaises(ChecklistSEDIncompletoError):
            _use_case().ejecutar(dto, docente=_docente())

    def test_ambos_campos_obligatorios_presentes_exito(self):
        """Con fecha_incidente y estado_nna válidos, la alerta se crea."""
        dto = AlertaDTO(
            modulo='MOD-01', descripcion='Test', estudiante_id=1,
            fecha_incidente=_DT, estado_nna='alterado',
        )
        alerta = _use_case().ejecutar(dto, docente=_docente())
        self.assertIsNotNone(alerta.id)
        self.assertEqual(alerta.fecha_incidente, _DT)
        self.assertEqual(alerta.estado_nna, 'alterado')

    def test_checklist_sed_se_construye_con_tres_claves(self):
        """El use case construye checklist_sed con descripcion, fecha_incidente y estado_nna."""
        dto = AlertaDTO(
            modulo='MOD-01', descripcion='Hecho ocurrido a las 10am en el patio.',
            estudiante_id=1, fecha_incidente=_DT, estado_nna='estable',
        )
        alerta = _use_case().ejecutar(dto, docente=_docente())
        self.assertIsNotNone(alerta.checklist_sed)
        self.assertEqual(alerta.checklist_sed['descripcion'], dto.descripcion)
        self.assertEqual(alerta.checklist_sed['estado_nna'], 'estable')
        self.assertIn('fecha_incidente', alerta.checklist_sed)
        self.assertEqual(len(alerta.checklist_sed), 3)

    def test_campos_opcionales_se_persisten(self):
        """testigos_evidencias y registro_acciones se persisten si se envían."""
        dto = AlertaDTO(
            modulo='MOD-01', descripcion='Test', estudiante_id=1,
            fecha_incidente=_DT, estado_nna='estable',
            testigos_evidencias='Dos compañeros presenciaron el hecho',
            registro_acciones='Se notificó a orientación el 02/06/2025',
        )
        alerta = _use_case().ejecutar(dto, docente=_docente())
        self.assertEqual(alerta.testigos_evidencias, 'Dos compañeros presenciaron el hecho')
        self.assertEqual(alerta.registro_acciones, 'Se notificó a orientación el 02/06/2025')

    def test_tres_estados_nna_validos_son_aceptados(self):
        """estable, alterado y riesgo_inminente deben pasar la validación."""
        for estado in ('estable', 'alterado', 'riesgo_inminente'):
            dto = AlertaDTO(
                modulo='MOD-02', descripcion='Test', estudiante_id=1,
                fecha_incidente=_DT, estado_nna=estado,
            )
            alerta = _use_case().ejecutar(dto, docente=_docente())
            self.assertEqual(alerta.estado_nna, estado)


# ==============================================================================
# Tests de API (con base de datos)
# ==============================================================================

class TestChecklistSEDAPI(TestCase):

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
        self._url = '/api/v1/alertas/registrar/'

    def _payload(self, **kwargs):
        base = {
            'modulo': 'MOD-01',
            'descripcion': 'Test de alerta con checklist SED completo.',
            'estudiante_id': 42,
            'fecha_incidente': '2025-06-01T14:30:00Z',
            'estado_nna': 'estable',
        }
        base.update(kwargs)
        # Eliminar claves con valor None (campo omitido, no inválido)
        return {k: v for k, v in base.items() if v is not None}

    def test_checklist_completo_201(self):
        """Checklist SED completo → alerta creada con todos los campos en la respuesta."""
        self.client.force_authenticate(user=self.docente)
        response = self.client.post(self._url, self._payload(), format='json')
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertIn('id', data)
        self.assertIsNotNone(data['fecha_incidente'])
        self.assertEqual(data['estado_nna'], 'estable')
        self.assertIsNone(data['testigos_evidencias'])
        self.assertIsNone(data['registro_acciones'])

    def test_fecha_incidente_faltante_400(self):
        """Sin fecha_incidente → 400."""
        self.client.force_authenticate(user=self.docente)
        response = self.client.post(self._url, self._payload(fecha_incidente=None), format='json')
        self.assertEqual(response.status_code, 400)

    def test_estado_nna_faltante_400(self):
        """Sin estado_nna → 400."""
        self.client.force_authenticate(user=self.docente)
        response = self.client.post(self._url, self._payload(estado_nna=None), format='json')
        self.assertEqual(response.status_code, 400)

    def test_estado_nna_invalido_400(self):
        """estado_nna con valor inválido → 400."""
        self.client.force_authenticate(user=self.docente)
        response = self.client.post(self._url, self._payload(estado_nna='invalido'), format='json')
        self.assertEqual(response.status_code, 400)

    def test_testigos_evidencias_opcional(self):
        """testigos_evidencias omitido → alerta creada."""
        self.client.force_authenticate(user=self.docente)
        payload = self._payload(testigos_evidencias=None)
        response = self.client.post(self._url, payload, format='json')
        self.assertEqual(response.status_code, 201)

    def test_registro_acciones_opcional(self):
        """registro_acciones omitido → alerta creada."""
        self.client.force_authenticate(user=self.docente)
        payload = self._payload(registro_acciones=None)
        response = self.client.post(self._url, payload, format='json')
        self.assertEqual(response.status_code, 201)

    def test_campos_opcionales_en_respuesta_cuando_se_envian(self):
        """testigos_evidencias y registro_acciones enviados → aparecen en la respuesta 201."""
        self.client.force_authenticate(user=self.docente)
        payload = self._payload(
            testigos_evidencias='Dos compañeros presenciaron el hecho.',
            registro_acciones='Se notificó a orientación el 02/06/2025.',
        )
        response = self.client.post(self._url, payload, format='json')
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data['testigos_evidencias'], 'Dos compañeros presenciaron el hecho.')
        self.assertEqual(data['registro_acciones'], 'Se notificó a orientación el 02/06/2025.')

    def test_fecha_incidente_en_respuesta_coincide_con_enviada(self):
        """La fecha_incidente retornada en 201 debe corresponder a la enviada."""
        self.client.force_authenticate(user=self.docente)
        response = self.client.post(self._url, self._payload(), format='json')
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertIn('fecha_incidente', data)
        self.assertIn('2025-06-01', data['fecha_incidente'])

    # --- T-06.4: checklist_sed persiste en BD ---

    def test_checklist_sed_en_respuesta_201(self):
        """
        Gherkin: 'el checklist queda guardado como parte del registro'
        → checklist_sed aparece en la respuesta 201.
        """
        self.client.force_authenticate(user=self.docente)
        response = self.client.post(self._url, self._payload(), format='json')
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertIn('checklist_sed', data)
        checklist = data['checklist_sed']
        self.assertIn('descripcion', checklist)
        self.assertIn('fecha_incidente', checklist)
        self.assertIn('estado_nna', checklist)

    def test_checklist_sed_persiste_en_db(self):
        """
        El JSONField checklist_sed queda almacenado en AlertaORM.
        """
        from at360.adapters.db.alertas.models import AlertaORM
        self.client.force_authenticate(user=self.docente)
        response = self.client.post(self._url, self._payload(), format='json')
        self.assertEqual(response.status_code, 201)

        orm = AlertaORM.objects.get(id=response.json()['id'])
        self.assertIsNotNone(orm.checklist_sed)
        self.assertEqual(orm.checklist_sed['estado_nna'], 'estable')

    def test_descripcion_vacia_400_sin_registro_parcial(self):
        """
        Gherkin: 'deja el campo Descripción vacío → Guardar permanece deshabilitado'
        → backend devuelve 400, no hay registro parcial en DB.
        """
        from at360.adapters.db.alertas.models import AlertaORM
        self.client.force_authenticate(user=self.docente)
        conteo_antes = AlertaORM.objects.count()
        response = self.client.post(self._url, self._payload(descripcion=''), format='json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(AlertaORM.objects.count(), conteo_antes)
