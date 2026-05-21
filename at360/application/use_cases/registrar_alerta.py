from at360.domain.alerta import Alerta, MODULOS_VALIDOS, ESTADOS_NNA_VALIDOS
from at360.application.dtos.alerta_dto import AlertaDTO
from at360.ports.repositories import IAlertaRepository
from at360.domain.usuario import Usuario


TRIAGE_MAP = {
    'MOD-01': 'critico',
    'MOD-02': 'alto',
    'MOD-03': 'critico',
    'MOD-04': 'alto',
    'MOD-05': 'medio',
    'MOD-06': 'medio',
}


class ModuloInvalidoError(Exception):
    pass


class ChecklistSEDIncompletoError(Exception):
    pass


class RegistrarAlertaUseCase:

    def __init__(self, repo: IAlertaRepository):
        self._repo = repo

    def ejecutar(self, dto: AlertaDTO, docente: Usuario) -> Alerta:
        if dto.modulo not in MODULOS_VALIDOS:
            raise ModuloInvalidoError(f'Módulo "{dto.modulo}" no válido.')

        if dto.fecha_incidente is None:
            raise ChecklistSEDIncompletoError(
                'El campo "Fecha y hora del incidente" es obligatorio.'
            )
        if dto.estado_nna is None:
            raise ChecklistSEDIncompletoError(
                'El campo "Estado del NNA al momento" es obligatorio.'
            )
        if dto.estado_nna not in ESTADOS_NNA_VALIDOS:
            raise ChecklistSEDIncompletoError(
                f'Valor de estado_nna no válido: "{dto.estado_nna}". '
                'Use: estable, alterado, riesgo_inminente.'
            )

        nivel_riesgo = TRIAGE_MAP[dto.modulo]
        checklist_sed = {
            'descripcion': dto.descripcion,
            'fecha_incidente': dto.fecha_incidente.isoformat(),
            'estado_nna': dto.estado_nna,
        }
        alerta = Alerta(
            id=None,
            modulo=dto.modulo,
            estado='activa',
            nivel_riesgo=nivel_riesgo,
            descripcion=dto.descripcion,
            estudiante_id=dto.estudiante_id,
            docente_id=docente.id,
            fecha_incidente=dto.fecha_incidente,
            estado_nna=dto.estado_nna,
            testigos_evidencias=dto.testigos_evidencias,
            registro_acciones=dto.registro_acciones,
            timestamp=None,
            checklist_sed=checklist_sed,
        )

        return self._repo.guardar(alerta)
