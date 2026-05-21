from rest_framework import serializers
from at360.application.commands.generar_otp import GenerarOTPCommand
from at360.application.commands.vincular_padre import VincularPadreCommand
from at360.application.commands.revocar_acceso import RevocarAccesoCommand


class GenerarOTPSerializer(serializers.Serializer):
    estudiante_id = serializers.IntegerField(min_value=1)

    def to_command(self) -> GenerarOTPCommand:
        return GenerarOTPCommand(estudiante_id=self.validated_data['estudiante_id'])


class RegistroPadreSerializer(serializers.Serializer):
    token           = serializers.CharField()
    correo          = serializers.EmailField()
    nombre_completo = serializers.CharField(max_length=255)
    sede_id         = serializers.IntegerField(min_value=1)
    contrasena      = serializers.CharField(min_length=8, write_only=True)

    def to_command(self) -> VincularPadreCommand:
        return VincularPadreCommand(
            raw_token=self.validated_data['token'],
            correo_padre=self.validated_data['correo'],
            nombre_padre=self.validated_data['nombre_completo'],
            sede_id=self.validated_data['sede_id'],
        )


class RevocarAccesoSerializer(serializers.Serializer):
    razon = serializers.CharField(min_length=20, max_length=1000)

    def to_command(self, padre_id: int, coordinador_correo: str) -> RevocarAccesoCommand:
        return RevocarAccesoCommand(
            padre_id=padre_id,
            razon=self.validated_data['razon'],
            coordinador_correo=coordinador_correo,
        )
