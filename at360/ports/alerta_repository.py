from abc import ABC, abstractmethod
from ..domain.alerta import Alerta


class AlertaRepository(ABC):

    @abstractmethod
    def guardar(self, alerta: Alerta) -> Alerta:
        """Guarda una alerta nueva en la base de datos"""
        pass

    @abstractmethod
    def buscar_por_id(self, alerta_id: int) -> Alerta:
        """Busca una alerta por su ID"""
        pass

    @abstractmethod
    def listar_por_estudiante(self, estudiante_id: int) -> list:
        """Lista todas las alertas de un estudiante"""
        pass
