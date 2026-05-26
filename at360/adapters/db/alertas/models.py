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
        ('validada', 'Validada'),
        ('validada_coordinador', 'Validada por Coordinador'),
        ('escalada', 'Escalada Automaticamente'),
        ('cerrada', 'Cerrada'),
    ]

    NIVEL_RIESGO_CHOICES = [
        ('critico', 'Critico'),
        ('alto', 'Alto'),
        ('medio', 'Medio'),
    ]

    ESTADO_NNA_CHOICES = [
        ('estable', 'Estable'),
        ('alterado', 'Alterado'),
        ('riesgo_inminente', 'Riesgo Inminente'),
    ]

    modulo             = models.CharField(max_length=6, choices=MODULO_CHOICES)
    estado             = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='activa')
    nivel_riesgo       = models.CharField(max_length=10, choices=NIVEL_RIESGO_CHOICES)
    descripcion        = models.TextField(max_length=2000)
    estudiante_id      = models.IntegerField()
    docente_id         = models.IntegerField()
    fecha_incidente    = models.DateTimeField(null=True, blank=True)
    estado_nna         = models.CharField(max_length=20, choices=ESTADO_NNA_CHOICES, null=True, blank=True)
    testigos_evidencias = models.TextField(max_length=2000, null=True, blank=True)
    registro_acciones   = models.TextField(max_length=2000, null=True, blank=True)
    checklist_sed            = models.JSONField(null=True, blank=True)
    timestamp                = models.DateTimeField(auto_now_add=True)
    ultimo_seguimiento_en    = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = 'alertas'
        ordering = ['-timestamp']

    def __str__(self):
        return f'[{self.modulo}] {self.get_estado_display()} - {self.timestamp:%Y-%m-%d %H:%M}'