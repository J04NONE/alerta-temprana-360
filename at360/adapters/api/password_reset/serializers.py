from rest_framework import serializers
from at360.application.commands.recuperar_contrasena import (
    SolicitarResetCommand,
    RestablecerCommand,
)


class SolicitarResetSerializer(serializers.Serializer):
    correo = serializers.EmailField()

    def to_command(self) -> SolicitarResetCommand:
        return SolicitarResetCommand(correo=self.validated_data['correo'])


class RestablecerSerializer(serializers.Serializer):
    correo          = serializers.EmailField()
    token           = serializers.CharField()
    nueva_contrasena = serializers.CharField(min_length=8, write_only=True)

    def to_command(self) -> RestablecerCommand:
        return RestablecerCommand(
            correo=self.validated_data['correo'],
            raw_token=self.validated_data['token'],
            nueva_contrasena=self.validated_data['nueva_contrasena'],
        )
