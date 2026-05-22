from django.db import models


class GrupoAsignacionORM(models.Model):
    docente_id      = models.IntegerField()
    estudiante_id   = models.IntegerField()
    nombre_estudiante = models.CharField(max_length=200)
    confirmado_en   = models.DateTimeField(null=True, blank=True)
    vigente_hasta   = models.DateTimeField(null=True, blank=True)
    activo             = models.BooleanField(default=True)
    novedad_pendiente  = models.BooleanField(default=False)
    creado_en          = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label      = 'grupos'
        unique_together = [['docente_id', 'estudiante_id']]
        ordering        = ['nombre_estudiante']

    def __str__(self):
        return f'Docente {self.docente_id} → {self.nombre_estudiante}'
