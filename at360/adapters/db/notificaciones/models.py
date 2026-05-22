from django.db import models


TIPO_CHOICES = [
    ('nueva_alerta', 'Nueva Alerta'),
    ('caso_escalado', 'Caso Escalado'),
    ('confirmacion_requerida', 'Confirmación Requerida'),
    ('handoff_pendiente', 'Hand-off Pendiente'),
    ('revocacion_acceso', 'Revocación de Acceso'),
]


class NotificacionORM(models.Model):
    actor_id = models.IntegerField()
    tipo = models.CharField(max_length=25, choices=TIPO_CHOICES)
    titulo = models.CharField(max_length=200)
    mensaje = models.TextField(max_length=500, null=True, blank=True)
    link = models.CharField(max_length=200, null=True, blank=True)
    leida = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'notificaciones'
        ordering = ['-timestamp']

    def __str__(self):
        return f'[{self.get_tipo_display()}] {self.titulo} — {self.timestamp:%Y-%m-%d %H:%M}'
