import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from at360.domain.recuperar_contrasena import TokenReset
from at360.ports.repositories import (
    IOpcTokenResetRepository,
    IUsuarioRepository,
)


class CorreoNoRegistradoError(Exception):
    pass


class TokenResetInvalidoError(Exception):
    pass


class TokenResetVencidoError(Exception):
    pass


class TokenResetYaUsadoError(Exception):
    pass


@dataclass(frozen=True)
class SolicitarResetCommand:
    correo: str


@dataclass(frozen=True)
class RestablecerCommand:
    correo: str
    raw_token: str
    nueva_contrasena: str


class SolicitarResetHandler:
    VIGENCIA_HORAS = 1

    def __init__(
        self,
        usuario_repo: IUsuarioRepository,
        token_repo: IOpcTokenResetRepository,
    ):
        self._usuario_repo = usuario_repo
        self._token_repo = token_repo

    def handle(self, command: SolicitarResetCommand) -> str:
        if not self._usuario_repo.existe_por_correo(command.correo):
            raise CorreoNoRegistradoError(
                'No existe una cuenta asociada a este correo institucional.'
            )

        self._token_repo.invalidar_tokens_anteriores(command.correo)

        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        ahora = datetime.now(tz=timezone.utc)
        expira_en = ahora + timedelta(hours=self.VIGENCIA_HORAS)

        token_domain = TokenReset(
            id=None,
            correo=command.correo,
            token_hash=token_hash,
            creado_en=ahora,
            expira_en=expira_en,
            usado=False,
        )
        self._token_repo.guardar(token_domain)

        return raw_token


class RestablecerHandler:

    def __init__(
        self,
        usuario_repo: IUsuarioRepository,
        token_repo: IOpcTokenResetRepository,
    ):
        self._usuario_repo = usuario_repo
        self._token_repo = token_repo

    def handle(self, command: RestablecerCommand) -> None:
        token_hash = hashlib.sha256(command.raw_token.encode()).hexdigest()
        token = self._token_repo.buscar_por_hash(token_hash)

        if token is None:
            raise TokenResetInvalidoError(
                'El token de recuperación no es válido o no existe.'
            )

        if token.correo != command.correo:
            raise TokenResetInvalidoError(
                'El token de recuperación no corresponde a este correo.'
            )

        ahora = datetime.now(tz=timezone.utc)
        if token.esta_vencido(ahora):
            raise TokenResetVencidoError(
                'El token de recuperación ha vencido. Solicite uno nuevo.'
            )

        if token.usado:
            raise TokenResetYaUsadoError(
                'Este token ya fue utilizado. Cada token es de un solo uso.'
            )

        self._usuario_repo.actualizar_contrasena(command.correo, command.nueva_contrasena)
        self._token_repo.marcar_usado(token.id)

        self._token_repo.invalidar_tokens_anteriores(command.correo)
