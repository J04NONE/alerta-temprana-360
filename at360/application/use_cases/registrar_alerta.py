from ..dtos.alerta_dto import AlertaDTO
from ...ports.alerta_repository import AlertaRepository
from ...domain.alerta import Alerta


TRIAGE_MAP = {
    'MOD-01': 'critico',
    'MOD-02': 'alto',
    'MOD-03': 'critico',
    'MOD-04': 'alto',
    'MOD-05': 'medio',
    'MOD-06': 'medio',
}


class RegistrarAlerta:

    def __init__(self, repo: AlertaRepository):
        self.repo = repo

    def ejecutar(self, dto: AlertaDTO, docente) -> Alerta:

        # RLS: el docente solo puede registrar alertas de sus propios estudiantes
        if dto.estudiante.grupo.docente != docente:
            raise PermissionError("No tienes permiso para registrar alertas de este estudiante.")

        # Triage automático según módulo (T-05.3)
        nivel_riesgo = TRIAGE_MAP.get(dto.modulo, 'medio')

        alerta = Alerta(
            modulo=dto.modulo,
            descripcion=dto.descripcion,
            estudiante=dto.estudiante,
            docente=docente,
            nivel_riesgo=nivel_riesgo,
        )

        return self.repo.guardar(alerta)
