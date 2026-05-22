from django.db.models import Case, IntegerField, Value, When

from at360.ports.repositories import IAlertaRepository
from at360.domain.alerta import Alerta
from .models import AlertaORM

_ORDEN_CRITICIDAD = Case(
    When(nivel_riesgo='critico', then=Value(0)),
    When(nivel_riesgo='alto',    then=Value(1)),
    When(nivel_riesgo='medio',   then=Value(2)),
    default=Value(3),
    output_field=IntegerField(),
)


class AlertaRepositorioDB(IAlertaRepository):

    def guardar(self, alerta: Alerta) -> Alerta:
        orm = AlertaORM(
            modulo=alerta.modulo,
            estado=alerta.estado,
            nivel_riesgo=alerta.nivel_riesgo,
            descripcion=alerta.descripcion,
            estudiante_id=alerta.estudiante_id,
            docente_id=alerta.docente_id,
            fecha_incidente=alerta.fecha_incidente,
            estado_nna=alerta.estado_nna,
            testigos_evidencias=alerta.testigos_evidencias,
            registro_acciones=alerta.registro_acciones,
            checklist_sed=alerta.checklist_sed,
        )
        orm.save()
        return self._to_domain(orm)

    def buscar_por_id(self, alerta_id: int) -> Alerta:
        return self._to_domain(AlertaORM.objects.get(id=alerta_id))

    def listar_por_estudiante(self, estudiante_id: int) -> list[Alerta]:
        return [self._to_domain(o) for o in AlertaORM.objects.filter(estudiante_id=estudiante_id)]

    def actualizar_estado(self, alerta_id: int, nuevo_estado: str) -> Alerta:
        AlertaORM.objects.filter(pk=alerta_id).update(estado=nuevo_estado)
        return self._to_domain(AlertaORM.objects.get(pk=alerta_id))

    def actualizar_ultimo_seguimiento(self, alerta_id: int, timestamp) -> None:
        AlertaORM.objects.filter(pk=alerta_id).update(ultimo_seguimiento_en=timestamp)

    def listar_activas_por_criticidad(self) -> list[Alerta]:
        qs = (
            AlertaORM.objects
            .filter(estado__in=['activa', 'en_seguimiento'])
            .annotate(orden=_ORDEN_CRITICIDAD)
            .order_by('orden', 'timestamp')
        )
        return [self._to_domain(o) for o in qs]

    @staticmethod
    def _to_domain(orm: AlertaORM) -> Alerta:
        return Alerta(
            id=orm.id,
            modulo=orm.modulo,
            estado=orm.estado,
            nivel_riesgo=orm.nivel_riesgo,
            descripcion=orm.descripcion,
            estudiante_id=orm.estudiante_id,
            docente_id=orm.docente_id,
            fecha_incidente=orm.fecha_incidente,
            estado_nna=orm.estado_nna,
            testigos_evidencias=orm.testigos_evidencias,
            registro_acciones=orm.registro_acciones,
            timestamp=orm.timestamp,
            checklist_sed=orm.checklist_sed,
            ultimo_seguimiento_en=orm.ultimo_seguimiento_en,
        )
