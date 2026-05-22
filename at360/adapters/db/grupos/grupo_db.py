from datetime import datetime, timezone, timedelta

from at360.domain.grupo import GrupoAsignacion, DIAS_VIGENCIA
from at360.ports.repositories import IGrupoRepository
from .models import GrupoAsignacionORM


class GrupoRepositorioDB(IGrupoRepository):

    def listar_por_docente(self, docente_id: int) -> list[GrupoAsignacion]:
        qs = GrupoAsignacionORM.objects.filter(docente_id=docente_id, activo=True)
        return [self._to_domain(o) for o in qs]

    def confirmar_grupo(self, docente_id: int) -> list[GrupoAsignacion]:
        ahora = datetime.now(tz=timezone.utc)
        vigente_hasta = ahora + timedelta(days=DIAS_VIGENCIA)
        GrupoAsignacionORM.objects.filter(docente_id=docente_id, activo=True).update(
            confirmado_en=ahora,
            vigente_hasta=vigente_hasta,
            novedad_pendiente=False,
        )
        return self.listar_por_docente(docente_id)

    def remover_estudiante(self, docente_id: int, estudiante_id: int) -> GrupoAsignacion:
        orm = GrupoAsignacionORM.objects.get(docente_id=docente_id, estudiante_id=estudiante_id, activo=True)
        orm.activo = False
        orm.save()
        return self._to_domain(orm)

    def crear_asignacion(
        self,
        docente_id: int,
        estudiante_id: int,
        nombre_estudiante: str,
        novedad_pendiente: bool = False,
    ) -> GrupoAsignacion:
        orm, _ = GrupoAsignacionORM.objects.update_or_create(
            docente_id    = docente_id,
            estudiante_id = estudiante_id,
            defaults      = {
                'nombre_estudiante': nombre_estudiante,
                'confirmado_en':     None,
                'vigente_hasta':     None,
                'activo':            True,
                'novedad_pendiente': novedad_pendiente,
            },
        )
        return self._to_domain(orm)

    def tiene_confirmacion_vigente(self, docente_id: int) -> bool:
        ahora = datetime.now(tz=timezone.utc)
        return GrupoAsignacionORM.objects.filter(
            docente_id=docente_id,
            activo=True,
            vigente_hasta__gt=ahora,
        ).exists()

    @staticmethod
    def _to_domain(orm: GrupoAsignacionORM) -> GrupoAsignacion:
        return GrupoAsignacion(
            id=orm.id,
            docente_id=orm.docente_id,
            estudiante_id=orm.estudiante_id,
            nombre_estudiante=orm.nombre_estudiante,
            confirmado_en=orm.confirmado_en,
            vigente_hasta=orm.vigente_hasta,
            activo=orm.activo,
            novedad_pendiente=orm.novedad_pendiente,
        )
