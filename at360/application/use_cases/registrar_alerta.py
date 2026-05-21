from at360.domain.alerta import Alerta, MODULOS_VALIDOS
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


class RegistrarAlertaUseCase:

    def __init__(self, repo: IAlertaRepository):
        self._repo = repo

    def ejecutar(self, dto: AlertaDTO, docente: Usuario) -> Alerta:
        if dto.modulo not in MODULOS_VALIDOS:
            raise ModuloInvalidoError(f'Módulo "{dto.modulo}" no válido.')

        nivel_riesgo = TRIAGE_MAP[dto.modulo]
        alerta = Alerta(
            id=None,
            modulo=dto.modulo,
            estado='activa',
            nivel_riesgo=nivel_riesgo,
            descripcion=dto.descripcion,
            estudiante_id=dto.estudiante_id,
            docente_id=docente.id,
            timestamp=None,
        )

        return self._repo.guardar(alerta)
