from abc import ABC, abstractmethod
from at360.domain.usuario import Usuario


class IUsuarioRepository(ABC):

    @abstractmethod
    def guardar(self, usuario: Usuario) -> Usuario: ...

    @abstractmethod
    def existe_por_correo(self, correo: str) -> bool: ...


class IAuditoriaRepository(ABC):

    @abstractmethod
    def registrar(self, actor_correo: str, evento: str, detalle: dict) -> None: ...
