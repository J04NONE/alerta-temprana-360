from at360.domain.seguimiento import Seguimiento
from at360.ports.repositories import ISeguimientoRepository
from .models import SeguimientoORM


class DjangoSeguimientoRepository(ISeguimientoRepository):

    def guardar(self, seguimiento: Seguimiento) -> Seguimiento:
        orm = SeguimientoORM.objects.create(
            alerta_id=seguimiento.alerta_id,
            actor_id=seguimiento.actor_id,
            tipo_intervencion=seguimiento.tipo_intervencion,
            observaciones=seguimiento.observaciones,
        )
        return self._to_domain(orm)

    def listar_por_alerta(self, alerta_id: int) -> list[Seguimiento]:
        return [
            self._to_domain(o)
            for o in SeguimientoORM.objects.filter(alerta_id=alerta_id)
        ]

    @staticmethod
    def _to_domain(orm: SeguimientoORM) -> Seguimiento:
        return Seguimiento(
            id=orm.pk,
            alerta_id=orm.alerta_id,
            actor_id=orm.actor_id,
            tipo_intervencion=orm.tipo_intervencion,
            observaciones=orm.observaciones,
            timestamp=orm.timestamp,
        )
