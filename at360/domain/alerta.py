from django.db import models


class Alerta(models.Model):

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
        ('remitida', 'Remitida a Orientación'),
        ('cerrada', 'Cerrada'),
    ]

    NIVEL_RIESGO_CHOICES = [
        ('critico', 'Crítico'),
        ('alto', 'Alto'),
        ('medio', 'Medio'),
    ]

    modulo        = models.CharField(max_length=6, choices=MODULO_CHOICES)
    estado        = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='activa')
    nivel_riesgo  = models.CharField(max_length=10, choices=NIVEL_RIESGO_CHOICES)
    timestamp     = models.DateTimeField(auto_now_add=True)
    descripcion   = models.TextField(max_length=2000)

    # Relaciones — siguen el mismo patrón que usuario.py y vinculo.py
    estudiante    = models.ForeignKey(
                        'domain.Usuario',
                        on_delete=models.PROTECT,
                        related_name='alertas_estudiante'
                    )
    docente       = models.ForeignKey(
                        'domain.Usuario',
                        on_delete=models.PROTECT,
                        related_name='alertas_docente'
                    )

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"[{self.modulo}] {self.get_estado_display()} — {self.timestamp:%Y-%m-%d %H:%M}"
