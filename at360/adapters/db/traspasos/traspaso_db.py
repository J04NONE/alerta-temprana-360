from datetime import datetime, timezone

from at360.domain.handoff import TraspasoResponsabilidad
from at360.ports.repositories import ITraspasoRepository
from .models import TraspasoResponsabilidadORM


class TraspasoRepositorioDB(ITraspasoRepository):

    def crear_traspaso(
        self,
        estudiante_id: int,
        nombre_estudiante: str,
        docente_origen_id: int,
        docente_receptor_id: int,
    ) -> TraspasoResponsabilidad:
        orm = TraspasoResponsabilidadORM.objects.create(
            estudiante_id       = estudiante_id,
            nombre_estudiante   = nombre_estudiante,
            docente_origen_id   = docente_origen_id,
            docente_receptor_id = docente_receptor_id,
            estado              = 'pendiente',
        )
        return self._to_domain(orm)

    def buscar_por_id(self, traspaso_id: int) -> TraspasoResponsabilidad:
        try:
            orm = TraspasoResponsabilidadORM.objects.get(pk=traspaso_id)
        except TraspasoResponsabilidadORM.DoesNotExist:
            raise ValueError(f'Traspaso {traspaso_id} no encontrado.')
        return self._to_domain(orm)

    def responder_traspaso(self, traspaso_id: int, nuevo_estado: str) -> TraspasoResponsabilidad:
        TraspasoResponsabilidadORM.objects.filter(pk=traspaso_id).update(
            estado        = nuevo_estado,
            respondido_en = datetime.now(tz=timezone.utc),
        )
        return self.buscar_por_id(traspaso_id)

    def listar_pendientes_por_receptor(self, receptor_id: int) -> list[TraspasoResponsabilidad]:
        qs = TraspasoResponsabilidadORM.objects.filter(
            docente_receptor_id=receptor_id,
            estado='pendiente',
        )
        return [self._to_domain(o) for o in qs]

    def tiene_traspaso_pendiente(self, estudiante_id: int) -> bool:
        return TraspasoResponsabilidadORM.objects.filter(
            estudiante_id=estudiante_id,
            estado='pendiente',
        ).exists()

    def listar_por_docente_origen(self, docente_id: int) -> list[TraspasoResponsabilidad]:
        qs = TraspasoResponsabilidadORM.objects.filter(docente_origen_id=docente_id)
        return [self._to_domain(o) for o in qs]

    @staticmethod
    def _to_domain(orm: TraspasoResponsabilidadORM) -> TraspasoResponsabilidad:
        return TraspasoResponsabilidad(
            id                  = orm.id,
            estudiante_id       = orm.estudiante_id,
            nombre_estudiante   = orm.nombre_estudiante,
            docente_origen_id   = orm.docente_origen_id,
            docente_receptor_id = orm.docente_receptor_id,
            estado              = orm.estado,
            creado_en           = orm.creado_en,
            respondido_en       = orm.respondido_en,
        )
