from django.db import models


class ImportacionLogORM(models.Model):

    TIPO_CHOICES = [
        ('carga_masiva', 'Carga Masiva'),
        ('delta_csv', 'Delta CSV'),
    ]

    tipo       = models.CharField(max_length=20, choices=TIPO_CHOICES)
    archivo    = models.CharField(max_length=255)
    actor_id   = models.IntegerField()
    resultado  = models.JSONField(default=dict)
    estado     = models.CharField(max_length=20, default='exitoso')
    creado_en  = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'datos'
        ordering  = ['-creado_en']

    def __str__(self):
        return f'{self.get_tipo_display()} | {self.archivo} | {self.estado}'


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
