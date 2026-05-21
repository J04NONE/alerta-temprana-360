import logging

logger = logging.getLogger(__name__)


def notificar_coordinador(alerta_id: int) -> None:
    """
    Notificacion al coordinador para alertas criticas.
    Pendiente: requiere Celery configurado + modelo Sede/Grupo (HU-12).
    Por ahora solo loguea — implementar en iteracion de HU-05.
    """
    from at360.adapters.db.alertas.models import AlertaORM

    try:
        alerta = AlertaORM.objects.get(id=alerta_id)
    except AlertaORM.DoesNotExist:
        logger.error('[notificar_coordinador] Alerta %s no encontrada.', alerta_id)
        return

    if alerta.nivel_riesgo != 'critico':
        return

    logger.warning(
        '[notificar_coordinador] Alerta critica %s | modulo=%s | estudiante_id=%s — '
        'notificacion email pendiente hasta configuracion Celery + HU-12.',
        alerta_id, alerta.modulo, alerta.estudiante_id,
    )
