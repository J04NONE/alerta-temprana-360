from rest_framework import serializers
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.seguimientos.models import SeguimientoORM


class SeguimientoHistorialSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeguimientoORM
        fields = ['id', 'tipo_intervencion', 'observaciones', 'timestamp']


class AlertaHistorialCompletoSerializer(serializers.ModelSerializer):
    seguimientos = serializers.SerializerMethodField()

    class Meta:
        model = AlertaORM
        fields = ['id', 'modulo', 'estado', 'nivel_riesgo', 'descripcion', 'docente_id', 'timestamp', 'seguimientos']

    def get_seguimientos(self, obj):
        seguimientos_map = self.context.get('seguimientos_map', {})
        items = seguimientos_map.get(obj.id, [])
        return SeguimientoHistorialSerializer(items, many=True).data


class AlertaHistorialRestringidoSerializer(serializers.ModelSerializer):
    """Vista reducida para Padre: sin descripción ni seguimientos."""

    class Meta:
        model = AlertaORM
        fields = ['id', 'modulo', 'estado', 'nivel_riesgo', 'timestamp']
