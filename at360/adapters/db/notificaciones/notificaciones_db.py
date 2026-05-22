from at360.ports.repositories import INotificacionRepository
from at360.domain.notificacion import Notificacion
from .models import NotificacionORM


class NotificacionRepositorioDB(INotificacionRepository):

    def listar_por_actor(
        self,
        actor_id: int,
        solo_no_leidas: bool = False,
        tipo: str | None = None,
        limite: int = 50,
    ) -> list[Notificacion]:
        qs = NotificacionORM.objects.filter(actor_id=actor_id)
        if solo_no_leidas:
            qs = qs.filter(leida=False)
        if tipo:
            qs = qs.filter(tipo=tipo)
        qs = qs.order_by('-timestamp')[:limite]
        return [self._to_domain(o) for o in qs]

    def marcar_como_leida(self, notificacion_id: int) -> None:
        NotificacionORM.objects.filter(pk=notificacion_id).update(leida=True)

    def marcar_todas_como_leidas(self, actor_id: int) -> int:
        return NotificacionORM.objects.filter(actor_id=actor_id, leida=False).update(leida=True)

    def contar_no_leidas(self, actor_id: int) -> int:
        return NotificacionORM.objects.filter(actor_id=actor_id, leida=False).count()

    def guardar(self, notificacion: Notificacion) -> Notificacion:
        orm = NotificacionORM(
            actor_id=notificacion.actor_id,
            tipo=notificacion.tipo,
            titulo=notificacion.titulo,
            mensaje=notificacion.mensaje,
            link=notificacion.link,
            leida=notificacion.leida,
        )
        orm.save()
        return self._to_domain(orm)

    @staticmethod
    def _to_domain(orm: NotificacionORM) -> Notificacion:
        return Notificacion(
            id=orm.id,
            actor_id=orm.actor_id,
            tipo=orm.tipo,
            titulo=orm.titulo,
            mensaje=orm.mensaje,
            link=orm.link,
            leida=orm.leida,
            timestamp=orm.timestamp,
        )
