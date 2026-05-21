import logging

logger = logging.getLogger(__name__)


def notificar_coordinador(alerta_id: int, modulo: str, nivel_riesgo: str, estudiante_id: int) -> None:
    """
    Stub de notificación al coordinador.
    El use case pasa los datos del dominio directamente — no se toca la DB desde application/.
    Cuando Celery esté configurado, convertir a @shared_task y llamar con .delay() desde
    RegistrarAlertaUseCase después de self._repo.guardar(alerta).
    """
    if nivel_riesgo != 'critico':
        return

    logger.warning(
        '[notificar_coordinador] Alerta crítica %s | modulo=%s | estudiante_id=%s'
        ' — notificación email pendiente hasta Celery + HU-12.',
        alerta_id, modulo, estudiante_id,
    )
