from rest_framework import serializers
from at360.application.dtos.registrar_docente_dto import RegistrarDocenteDTO


class RegistrarDocenteSerializer(serializers.Serializer):
    correo          = serializers.EmailField()
    nombre_completo = serializers.CharField(max_length=255)
    sede_id         = serializers.IntegerField(min_value=1)

    def to_dto(self) -> RegistrarDocenteDTO:
        return RegistrarDocenteDTO(
            correo=self.validated_data['correo'],
            nombre_completo=self.validated_data['nombre_completo'],
            sede_id=self.validated_data['sede_id'],
        )
