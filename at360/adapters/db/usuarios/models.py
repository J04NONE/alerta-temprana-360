from django.contrib.auth.models import AbstractUser
from django.db import models


class UsuarioORM(AbstractUser):
    email        = models.EmailField(unique=True)
    rol          = models.CharField(max_length=20, default='Docente')
    sede_id      = models.IntegerField(null=True, blank=True)
    nivel_acceso = models.IntegerField(default=2)

    USERNAME_FIELD  = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        app_label = 'usuarios'


class LogAuditoriaORM(models.Model):
    actor_correo = models.EmailField()
    evento       = models.CharField(max_length=50)
    detalle      = models.JSONField(default=dict)
    timestamp    = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'usuarios'
        ordering  = ['-timestamp']


class OpcTokenResetORM(models.Model):
    correo     = models.EmailField()
    token_hash = models.CharField(max_length=64)  # SHA-256 → 64 hex chars
    creado_en  = models.DateTimeField(auto_now_add=True)
    expira_en  = models.DateTimeField()
    usado      = models.BooleanField(default=False)

    class Meta:
        app_label = 'usuarios'
        indexes = [
            models.Index(fields=['token_hash']),
            models.Index(fields=['correo', 'usado']),
        ]
