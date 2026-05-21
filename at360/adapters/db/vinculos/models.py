from django.db import models


class OTPTokenORM(models.Model):
    token_hash    = models.CharField(max_length=64, unique=True)  # SHA-256 → siempre 64 hex chars
    estudiante_id = models.IntegerField()
    valid_until   = models.DateTimeField()
    usado         = models.BooleanField(default=False)
    creado_en     = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'vinculos'
        indexes = [models.Index(fields=['token_hash'])]


class VinculoPadreEstudianteORM(models.Model):
    padre_id          = models.IntegerField()       # ref a UsuarioORM, sin FK (límite hexagonal)
    estudiante_id     = models.IntegerField()
    vinculado_en      = models.DateTimeField()
    activo            = models.BooleanField(default=True)
    revocado_en       = models.DateTimeField(null=True, blank=True)
    razon_revocacion  = models.TextField(null=True, blank=True)

    class Meta:
        app_label = 'vinculos'
        unique_together = [['padre_id', 'estudiante_id']]
