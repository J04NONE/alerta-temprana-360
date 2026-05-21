from django.db import models


class TraspasoResponsabilidadORM(models.Model):

    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('aceptado',  'Aceptado'),
        ('rechazado', 'Rechazado'),
        ('expirado',  'Expirado'),
    ]

    estudiante_id       = models.IntegerField()
    nombre_estudiante   = models.CharField(max_length=200)
    docente_origen_id   = models.IntegerField()
    docente_receptor_id = models.IntegerField()
    estado              = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    creado_en           = models.DateTimeField(auto_now_add=True)
    respondido_en       = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = 'traspasos'
        ordering  = ['-creado_en']

    def __str__(self):
        return f'Traspaso {self.id}: est={self.estudiante_id} {self.docente_origen_id}→{self.docente_receptor_id} [{self.estado}]'
