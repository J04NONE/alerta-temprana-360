from rest_framework import serializers
from at360.application.dtos.alerta_dto import AlertaDTO
from at360.domain.alerta import MODULOS_VALIDOS


from datetime import datetime


ESTADOS_NNA_VALIDOS = {'estable', 'alterado', 'riesgo_inminente'}


class RegistrarAlertaSerializer(serializers.Serializer):
    modulo              = serializers.ChoiceField(choices=sorted(MODULOS_VALIDOS))
    descripcion         = serializers.CharField(min_length=1, max_length=2000)
    estudiante_id       = serializers.IntegerField(min_value=1)
    fecha_incidente     = serializers.DateTimeField()
    estado_nna          = serializers.ChoiceField(choices=sorted(ESTADOS_NNA_VALIDOS))
    testigos_evidencias = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    registro_acciones   = serializers.CharField(required=False, allow_blank=True, max_length=2000)

    def to_dto(self) -> AlertaDTO:
        return AlertaDTO(
            modulo=self.validated_data['modulo'],
            descripcion=self.validated_data['descripcion'],
            estudiante_id=self.validated_data['estudiante_id'],
            fecha_incidente=self.validated_data['fecha_incidente'],
            estado_nna=self.validated_data['estado_nna'],
            testigos_evidencias=self.validated_data.get('testigos_evidencias'),
            registro_acciones=self.validated_data.get('registro_acciones'),
        )
