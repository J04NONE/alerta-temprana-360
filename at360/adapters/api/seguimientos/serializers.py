from rest_framework import serializers
from at360.application.dtos.seguimiento_dto import SeguimientoDTO
from at360.domain.seguimiento import TIPOS_INTERVENCION


class RegistrarSeguimientoSerializer(serializers.Serializer):
    tipo_intervencion = serializers.ChoiceField(choices=sorted(TIPOS_INTERVENCION))
    observaciones     = serializers.CharField(min_length=10, max_length=2000)

    def to_dto(self, alerta_id: int) -> SeguimientoDTO:
        return SeguimientoDTO(
            alerta_id=alerta_id,
            tipo_intervencion=self.validated_data['tipo_intervencion'],
            observaciones=self.validated_data['observaciones'],
        )
