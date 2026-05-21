from django.db import models
class DatoAcademicoORM(models.Model):

    estudiante_id  = models.IntegerField()
    nombre         = models.CharField(max_length=200)
    asignatura     = models.CharField(max_length=200)
    nota           = models.FloatField()
    num_matriculas = models.IntegerField(default=1)
    docente_id     = models.IntegerField()
    cargado_en     = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'datos'
        ordering  = ['-cargado_en']

    def __str__(self):
        return f'{self.nombre} | {self.asignatura} | nota={self.nota}'
