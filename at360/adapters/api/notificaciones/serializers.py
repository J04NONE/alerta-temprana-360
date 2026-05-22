from rest_framework import serializers
from at360.domain.notificacion import TIPOS_NOTIFICACION


class NotificacionSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    tipo = serializers.ChoiceField(choices=sorted(TIPOS_NOTIFICACION))
    titulo = serializers.CharField(max_length=200)
    mensaje = serializers.CharField(required=False, allow_null=True, max_length=500)
    link = serializers.CharField(required=False, allow_null=True, max_length=200)
    leida = serializers.BooleanField(read_only=True)
    timestamp = serializers.DateTimeField(read_only=True)
