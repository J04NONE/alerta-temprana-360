from django.db.models.signals import post_save
from django.dispatch import receiver
from ..domain.alerta import Alerta
from .tasks import notificar_coordinador


@receiver(post_save, sender=Alerta)
def alerta_creada(sender, instance, created, **kwargs):
    if created and instance.nivel_riesgo == 'critico':
        notificar_coordinador.delay(instance.id)
