from dataclasses import dataclass

from at360.domain.vinculo import VinculoPadreEstudiante
from at360.ports.repositories import (
    IAuditoriaRepository,
    IUsuarioRepository,
    IVinculoRepository,
)


class VinculoNoEncontradoError(Exception):
    pass


class RazonDemasiadoCortaError(Exception):
    pass


@dataclass(frozen=True)
class RevocarAccesoCommand:
    padre_id: int
    razon: str
    coordinador_correo: str


class RevocarAccesoHandler:

    RAZON_MIN_CHARS = 20

    def __init__(
        self,
        vinculo_repo: IVinculoRepository,
        usuario_repo: IUsuarioRepository,
        auditoria_repo: IAuditoriaRepository,
    ):
        self._vinculo_repo = vinculo_repo
        self._usuario_repo = usuario_repo
        self._auditoria = auditoria_repo

    def handle(self, command: RevocarAccesoCommand) -> VinculoPadreEstudiante:
        if len(command.razon.strip()) < self.RAZON_MIN_CHARS:
            raise RazonDemasiadoCortaError(
                f'La razón de revocación debe tener al menos {self.RAZON_MIN_CHARS} caracteres.'
            )

        vinculo = self._vinculo_repo.buscar_activo_por_padre(command.padre_id)
        if vinculo is None:
            raise VinculoNoEncontradoError(
                f'No existe un vínculo activo para el padre con id={command.padre_id}.'
            )

        vinculo_revocado = self._vinculo_repo.revocar_padre(command.padre_id, command.razon)
        self._usuario_repo.desactivar(command.padre_id)

        self._auditoria.registrar(
            actor_correo=command.coordinador_correo,
            evento='PADRE_ACCESO_REVOCADO',
            detalle={
                'padre_id': command.padre_id,
                'estudiante_id': vinculo.estudiante_id,
                'razon': command.razon,
            },
        )

        return vinculo_revocado
