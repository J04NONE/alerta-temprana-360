from abc import ABC, abstractmethod
from at360.domain.usuario import Usuario
from at360.domain.vinculo import TokenOTP, VinculoPadreEstudiante


class IUsuarioRepository(ABC):

    @abstractmethod
    def guardar(self, usuario: Usuario) -> Usuario: ...

    @abstractmethod
    def existe_por_correo(self, correo: str) -> bool: ...


class IAuditoriaRepository(ABC):

    @abstractmethod
    def registrar(self, actor_correo: str, evento: str, detalle: dict) -> None: ...


class IOTPTokenRepository(ABC):

    @abstractmethod
    def guardar(self, token: TokenOTP) -> TokenOTP: ...

    @abstractmethod
    def buscar_por_hash(self, token_hash: str) -> TokenOTP | None: ...

    @abstractmethod
    def marcar_usado(self, token_id: int) -> TokenOTP: ...


class IVinculoRepository(ABC):

    @abstractmethod
    def guardar(self, vinculo: VinculoPadreEstudiante) -> VinculoPadreEstudiante: ...
