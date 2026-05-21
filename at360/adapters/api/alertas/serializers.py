from rest_framework import serializers
from at360.application.dtos.alerta_dto import AlertaDTO
from at360.domain.alerta import MODULOS_VALIDOS


class RegistrarAlertaSerializer(serializers.Serializer):
    modulo        = serializers.ChoiceField(choices=sorted(MODULOS_VALIDOS))
    descripcion   = serializers.CharField(min_length=1, max_length=2000)
    estudiante_id = serializers.IntegerField(min_value=1)

    def to_dto(self) -> AlertaDTO:
        return AlertaDTO(
            modulo=self.validated_data['modulo'],
            descripcion=self.validated_data['descripcion'],
            estudiante_id=self.validated_data['estudiante_id'],
        )
