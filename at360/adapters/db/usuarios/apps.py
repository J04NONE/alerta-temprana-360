from django.apps import AppConfig


class UsuariosConfig(AppConfig):
    name  = 'at360.adapters.db.usuarios'  # ruta Python exacta al paquete
    label = 'usuarios'                     # alias en DB y en AUTH_USER_MODEL
    default_auto_field = 'django.db.models.BigAutoField'
