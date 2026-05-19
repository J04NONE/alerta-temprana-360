from rest_framework import serializers
from at360.application.commands.generar_otp import GenerarOTPCommand
from at360.application.commands.vincular_padre import VincularPadreCommand


class GenerarOTPSerializer(serializers.Serializer):
    estudiante_id = serializers.IntegerField(min_value=1)

    def to_command(self) -> GenerarOTPCommand:
        return GenerarOTPCommand(estudiante_id=self.validated_data['estudiante_id'])


class RegistroPadreSerializer(serializers.Serializer):
    token           = serializers.CharField()
    correo          = serializers.EmailField()
    nombre_completo = serializers.CharField(max_length=255)
    sede_id         = serializers.IntegerField(min_value=1)

    def to_command(self) -> VincularPadreCommand:
        return VincularPadreCommand(
            raw_token=self.validated_data['token'],
            correo_padre=self.validated_data['correo'],
            nombre_padre=self.validated_data['nombre_completo'],
            sede_id=self.validated_data['sede_id'],
        )
