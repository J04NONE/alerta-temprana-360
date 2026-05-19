from rest_framework import serializers
from at360.adapters.db.usuarios.models import LogAuditoriaORM


class AuditoriaLogSerializer(serializers.ModelSerializer):

    class Meta:
        model  = LogAuditoriaORM
        fields = ['id', 'actor_correo', 'evento', 'detalle', 'timestamp']
