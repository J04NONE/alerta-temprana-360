from django.db import models


class AlertaORM(models.Model):

    MODULO_CHOICES = [
        ('MOD-01', 'Abuso y Violencia'),
        ('MOD-02', 'Accidentalidad Escolar'),
        ('MOD-03', 'Conducta Suicida'),
        ('MOD-04', 'Consumo de SPA'),
        ('MOD-05', 'Maternidad/Paternidad Tempranas'),
        ('MOD-06', 'Trastornos de Aprendizaje'),
    ]

    ESTADO_CHOICES = [
        ('activa', 'Activa'),
        ('en_seguimiento', 'En Seguimiento'),
        ('remitida', 'Remitida a Orientacion'),
        ('cerrada', 'Cerrada'),
    ]

    NIVEL_RIESGO_CHOICES = [
        ('critico', 'Critico'),
        ('alto', 'Alto'),
        ('medio', 'Medio'),
    ]

    modulo        = models.CharField(max_length=6, choices=MODULO_CHOICES)
    estado        = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='activa')
    nivel_riesgo  = models.CharField(max_length=10, choices=NIVEL_RIESGO_CHOICES)
    descripcion   = models.TextField(max_length=2000)
    estudiante_id = models.IntegerField()   # sin FK hasta HU-12
    docente_id    = models.IntegerField()   # sin FK hasta HU-12
    timestamp     = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'alertas'
        ordering = ['-timestamp']

    def __str__(self):
        return f'[{self.modulo}] {self.estado} — {self.timestamp:%Y-%m-%d %H:%M}'
