from at360.adapters.db.datos.models import ImportacionLogORM
from at360.ports.repositories import IImportacionLogRepository


class ImportacionLogRepositorioDB(IImportacionLogRepository):

    def guardar(self, tipo: str, archivo: str, actor_id: int, resultado: dict, estado: str) -> None:
        ImportacionLogORM.objects.create(
            tipo=tipo,
            archivo=archivo,
            actor_id=actor_id,
            resultado=resultado,
            estado=estado,
        )

    def listar(self, tipo: str | None = None, limite: int = 50) -> list[dict]:
        qs = ImportacionLogORM.objects.all()
        if tipo:
            qs = qs.filter(tipo=tipo)
        return list(qs.values('id', 'tipo', 'archivo', 'actor_id', 'resultado', 'estado', 'creado_en')[:limite])
