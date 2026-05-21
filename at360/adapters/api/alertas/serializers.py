from rest_framework import serializers
from at360.application.dtos.alerta_dto import AlertaDTO


MODULOS_VALIDOS = ['MOD-01', 'MOD-02', 'MOD-03', 'MOD-04', 'MOD-05', 'MOD-06']


class RegistrarAlertaSerializer(serializers.Serializer):
    modulo        = serializers.ChoiceField(choices=MODULOS_VALIDOS)
    descripcion   = serializers.CharField(min_length=1, max_length=2000)
    estudiante_id = serializers.IntegerField(min_value=1)

    def to_dto(self) -> AlertaDTO:
        return AlertaDTO(
            modulo=self.validated_data['modulo'],
            descripcion=self.validated_data['descripcion'],
            estudiante_id=self.validated_data['estudiante_id'],
        )
