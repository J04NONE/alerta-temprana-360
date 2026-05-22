from abc import ABC, abstractmethod
from datetime import datetime
from at360.domain.usuario import Usuario
from at360.domain.vinculo import TokenOTP, VinculoPadreEstudiante
from at360.domain.alerta import Alerta
from at360.domain.seguimiento import Seguimiento
from at360.domain.grupo import GrupoAsignacion
from at360.domain.handoff import TraspasoResponsabilidad
from at360.domain.recuperar_contrasena import TokenReset


class IUsuarioRepository(ABC):

    @abstractmethod
    def guardar(self, usuario: Usuario) -> Usuario: ...

    @abstractmethod
    def existe_por_correo(self, correo: str) -> bool: ...

    @abstractmethod
    def desactivar(self, usuario_id: int) -> None: ...

    @abstractmethod
    def actualizar_contrasena(self, correo: str, nueva_contrasena: str) -> None: ...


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

    @abstractmethod
    def revocar_padre(self, padre_id: int, razon: str) -> VinculoPadreEstudiante: ...

    @abstractmethod
    def buscar_activo_por_padre(self, padre_id: int) -> VinculoPadreEstudiante | None: ...


class IAlertaRepository(ABC):

    @abstractmethod
    def guardar(self, alerta: Alerta) -> Alerta: ...

    @abstractmethod
    def buscar_por_id(self, alerta_id: int) -> Alerta: ...

    @abstractmethod
    def listar_por_estudiante(self, estudiante_id: int) -> list[Alerta]: ...

    @abstractmethod
    def actualizar_estado(self, alerta_id: int, nuevo_estado: str) -> Alerta: ...

    @abstractmethod
    def listar_activas_por_criticidad(self) -> list[Alerta]: ...

    @abstractmethod
    def actualizar_ultimo_seguimiento(self, alerta_id: int, timestamp: datetime) -> None: ...


class ISeguimientoRepository(ABC):

    @abstractmethod
    def guardar(self, seguimiento: Seguimiento) -> Seguimiento: ...

    @abstractmethod
    def listar_por_alerta(self, alerta_id: int) -> list[Seguimiento]: ...

class IImportacionLogRepository(ABC):

    @abstractmethod
    def guardar(self, tipo: str, archivo: str, actor_id: int, resultado: dict, estado: str) -> None: ...

    @abstractmethod
    def listar(self, tipo: str | None = None, limite: int = 50) -> list[dict]: ...


class IDatoAcademicoRepository(ABC):

    @abstractmethod
    def guardar_lote(self, datos: list) -> int: ...


class IGrupoRepository(ABC):

    @abstractmethod
    def listar_por_docente(self, docente_id: int) -> list[GrupoAsignacion]: ...

    @abstractmethod
    def confirmar_grupo(self, docente_id: int) -> list[GrupoAsignacion]: ...

    @abstractmethod
    def remover_estudiante(self, docente_id: int, estudiante_id: int) -> GrupoAsignacion: ...

    @abstractmethod
    def tiene_confirmacion_vigente(self, docente_id: int) -> bool: ...

    @abstractmethod
    def crear_asignacion(
        self,
        docente_id: int,
        estudiante_id: int,
        nombre_estudiante: str,
        novedad_pendiente: bool = False,
    ) -> GrupoAsignacion: ...


class IOpcTokenResetRepository(ABC):

    @abstractmethod
    def guardar(self, token: TokenReset) -> TokenReset: ...

    @abstractmethod
    def buscar_por_hash(self, token_hash: str) -> TokenReset | None: ...

    @abstractmethod
    def buscar_activo_por_correo(self, correo: str) -> list[TokenReset]: ...

    @abstractmethod
    def marcar_usado(self, token_id: int) -> TokenReset: ...

    @abstractmethod
    def invalidar_tokens_anteriores(self, correo: str) -> None: ...


class INotificacionRepository(ABC):

    @abstractmethod
    def listar_por_actor(
        self,
        actor_id: int,
        solo_no_leidas: bool = False,
        tipo: str | None = None,
        limite: int = 50,
    ) -> list: ...

    @abstractmethod
    def marcar_como_leida(self, notificacion_id: int) -> None: ...

    @abstractmethod
    def marcar_todas_como_leidas(self, actor_id: int) -> int: ...

    @abstractmethod
    def contar_no_leidas(self, actor_id: int) -> int: ...

    @abstractmethod
    def guardar(self, notificacion) -> None: ...


class ITraspasoRepository(ABC):

    @abstractmethod
    def crear_traspaso(
        self,
        estudiante_id: int,
        nombre_estudiante: str,
        docente_origen_id: int,
        docente_receptor_id: int,
    ) -> TraspasoResponsabilidad: ...

    @abstractmethod
    def buscar_por_id(self, traspaso_id: int) -> TraspasoResponsabilidad: ...

    @abstractmethod
    def responder_traspaso(self, traspaso_id: int, nuevo_estado: str) -> TraspasoResponsabilidad: ...

    @abstractmethod
    def listar_pendientes_por_receptor(self, receptor_id: int) -> list[TraspasoResponsabilidad]: ...

    @abstractmethod
    def listar_por_docente_origen(self, docente_id: int) -> list[TraspasoResponsabilidad]: ...

    @abstractmethod
    def tiene_traspaso_pendiente(self, estudiante_id: int) -> bool: ...
