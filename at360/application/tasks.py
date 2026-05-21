import logging

logger = logging.getLogger(__name__)


def notificar_coordinador(alerta_id: int) -> None:
    from at360.adapters.db.alertas.models import AlertaORM

    try:
        alerta = AlertaORM.objects.get(id=alerta_id)
    except AlertaORM.DoesNotExist:
        logger.error('[notificar_coordinador] Alerta %s no encontrada.', alerta_id)
        return

    if alerta.nivel_riesgo != 'critico':
        return

    logger.warning(
        '[notificar_coordinador] Alerta crítica %s | modulo=%s | estudiante_id=%s'
        ' — notificación email pendiente hasta Celery + HU-12.',
        alerta_id, alerta.modulo, alerta.estudiante_id,
    )
