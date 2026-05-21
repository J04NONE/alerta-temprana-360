from at360.ports.repositories import IAuditoriaRepository
from .models import LogAuditoriaORM


class AuditoriaRepositorioDB(IAuditoriaRepository):

    def registrar(self, actor_correo: str, evento: str, detalle: dict) -> None:
        LogAuditoriaORM.objects.create(
            actor_correo = actor_correo,
            evento       = evento,
            detalle      = detalle,
        )
