from datetime import datetime, timezone

from at360.domain.seguimiento import Seguimiento, TIPOS_INTERVENCION
from at360.application.dtos.seguimiento_dto import SeguimientoDTO
from at360.ports.repositories import ISeguimientoRepository, IAlertaRepository
from at360.domain.usuario import Usuario


class TipoIntervencionInvalidoError(Exception):
    pass


class AlertaNoEncontradaError(Exception):
    pass


class RegistrarSeguimientoUseCase:

    def __init__(self, seguimiento_repo: ISeguimientoRepository, alerta_repo: IAlertaRepository):
        self._seguimiento_repo = seguimiento_repo
        self._alerta_repo = alerta_repo

    def ejecutar(self, dto: SeguimientoDTO, actor: Usuario) -> Seguimiento:
        if dto.tipo_intervencion not in TIPOS_INTERVENCION:
            raise TipoIntervencionInvalidoError(
                f'Tipo "{dto.tipo_intervencion}" no válido. '
                f'Opciones: {sorted(TIPOS_INTERVENCION)}.'
            )

        try:
            alerta = self._alerta_repo.buscar_por_id(dto.alerta_id)
        except Exception:
            raise AlertaNoEncontradaError(f'Alerta {dto.alerta_id} no encontrada.')

        seguimiento = Seguimiento(
            id=None,
            alerta_id=dto.alerta_id,
            actor_id=actor.id,
            tipo_intervencion=dto.tipo_intervencion,
            observaciones=dto.observaciones,
            timestamp=None,
        )
        resultado = self._seguimiento_repo.guardar(seguimiento)
        self._alerta_repo.actualizar_ultimo_seguimiento(dto.alerta_id, datetime.now(tz=timezone.utc))

        if alerta.estado == 'activa':
            self._alerta_repo.actualizar_estado(dto.alerta_id, 'en_seguimiento')

        return resultado
