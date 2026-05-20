from ...ports.alerta_repository import AlertaRepository
from ...domain.alerta import Alerta


class AlertaRepositorioDB(AlertaRepository):

    def guardar(self, alerta: Alerta) -> Alerta:
        alerta.save()
        return alerta

    def buscar_por_id(self, alerta_id: int) -> Alerta:
        return Alerta.objects.get(id=alerta_id)

    def listar_por_estudiante(self, estudiante_id: int) -> list:
        return list(Alerta.objects.filter(estudiante_id=estudiante_id))
