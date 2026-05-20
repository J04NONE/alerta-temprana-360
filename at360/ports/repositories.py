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
