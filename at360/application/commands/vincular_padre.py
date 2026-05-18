import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone

from at360.domain.usuario import NivelAcceso, RolUsuario, Usuario
from at360.domain.vinculo import VinculoPadreEstudiante
from at360.ports.repositories import (
    IAuditoriaRepository,
    IOTPTokenRepository,
    IUsuarioRepository,
    IVinculoRepository,
)


class TokenInvalidoError(Exception):
    pass


class TokenVencidoError(Exception):
    pass


class TokenYaUtilizadoError(Exception):
    pass


@dataclass(frozen=True)
class VincularPadreCommand:
    raw_token: str
    correo_padre: str
    nombre_padre: str
    sede_id: int


class VincularPadreHandler:
    def __init__(
        self,
        otp_repo: IOTPTokenRepository,
        usuario_repo: IUsuarioRepository,
        vinculo_repo: IVinculoRepository,
        auditoria_repo: IAuditoriaRepository,
    ):
        self._otp_repo = otp_repo
        self._usuario_repo = usuario_repo
        self._vinculo_repo = vinculo_repo
        self._auditoria = auditoria_repo

    def handle(self, command: VincularPadreCommand) -> tuple[Usuario, VinculoPadreEstudiante]:
        token_hash = hashlib.sha256(command.raw_token.encode()).hexdigest()
        otp = self._otp_repo.buscar_por_hash(token_hash)

        if otp is None:
            raise TokenInvalidoError('El token OTP no existe o no es válido')

        ahora = datetime.now(tz=timezone.utc)

        if otp.esta_vencido(ahora):
            raise TokenVencidoError(
                'El token de vinculación ha vencido. Solicite uno nuevo en la institución.'
            )

        if otp.usado:
            raise TokenYaUtilizadoError(
                'Este token ya fue utilizado. Cada token es de un solo uso.'
            )

        padre = Usuario(
            id=None,
            correo=command.correo_padre,
            nombre_completo=command.nombre_padre,
            rol=RolUsuario.PADRE,
            sede_id=command.sede_id,
            nivel_acceso=NivelAcceso.ESTUDIANTE,
        )
        padre_guardado = self._usuario_repo.guardar(padre)

        self._otp_repo.marcar_usado(otp.id)

        vinculo = VinculoPadreEstudiante(
            id=None,
            padre_id=padre_guardado.id,
            estudiante_id=otp.estudiante_id,
            vinculado_en=ahora,
        )
        vinculo_guardado = self._vinculo_repo.guardar(vinculo)

        self._auditoria.registrar(
            actor_correo=command.correo_padre,
            evento='PADRE_VINCULADO',
            detalle={
                'estudiante_id': otp.estudiante_id,
                'padre_correo': command.correo_padre,
            },
        )

        return padre_guardado, vinculo_guardado
