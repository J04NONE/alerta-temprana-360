from celery import shared_task
from django.core.mail import send_mail
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


@shared_task
def notificar_coordinador(alerta_id: int):

    from ..domain.alerta import Alerta

    try:
        alerta = Alerta.objects.get(id=alerta_id)
    except Alerta.DoesNotExist:
        logger.error(f"[Celery] Alerta {alerta_id} no encontrada.")
        return

    if alerta.nivel_riesgo != 'critico':
        return

    coordinador_email = alerta.estudiante.grupo.sede.coordinador.user.email

    send_mail(
        subject=f'ALERTA CRÍTICA — {alerta.get_modulo_display()}',
        message=(
            f'Se registró una alerta crítica.\n\n'
            f'Módulo: {alerta.get_modulo_display()}\n'
            f'Estudiante: {alerta.estudiante}\n'
            f'Fecha: {alerta.timestamp:%Y-%m-%d %H:%M}\n'
            f'Descripción: {alerta.descripcion}\n\n'
            f'Ingresa al sistema para gestionar el caso.'
        ),
        from_email='alertas@at360.edu.co',
        recipient_list=[coordinador_email],
        fail_silently=False,
    )

    logger.info(
        f"[Celery] Notificación enviada | alerta_id={alerta_id} | "
        f"coordinador={coordinador_email} | ts={timezone.now()}"
    )
