from django.db import models


class SeguimientoORM(models.Model):

    TIPO_CHOICES = [
        ('llamada', 'Llamada al acudiente'),
        ('reunion', 'Reunión'),
        ('citacion', 'Citación'),
    ]

    alerta_id         = models.IntegerField()
    actor_id          = models.IntegerField()
    tipo_intervencion = models.CharField(max_length=20, choices=TIPO_CHOICES)
    observaciones     = models.TextField(max_length=2000)
    timestamp         = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'seguimientos'
        ordering = ['timestamp']

    def __str__(self):
        return f'[{self.tipo_intervencion}] Alerta {self.alerta_id} — {self.timestamp:%Y-%m-%d %H:%M}'
