from at360.domain.usuario import Usuario, NivelAcceso, RolUsuario
from at360.ports.repositories import IUsuarioRepository, IAuditoriaRepository
from at360.application.dtos.registrar_docente_dto import RegistrarDocenteDTO


class CorreoYaRegistradoError(Exception):
    pass


class RegistrarDocenteUseCase:

    def __init__(
        self,
        usuario_repo: IUsuarioRepository,
        auditoria_repo: IAuditoriaRepository,
    ):
        self._usuarios = usuario_repo
        self._auditoria = auditoria_repo

    def execute(self, dto: RegistrarDocenteDTO, actor_correo: str) -> Usuario:
        if self._usuarios.existe_por_correo(dto.correo):
            raise CorreoYaRegistradoError('El correo ya está registrado en el sistema')

        usuario = Usuario(
            id=None,
            correo=dto.correo,
            nombre_completo=dto.nombre_completo,
            rol=RolUsuario.DOCENTE,
            sede_id=dto.sede_id,
            nivel_acceso=NivelAcceso.DOCENTE,
        )
        guardado = self._usuarios.guardar(usuario)
        self._auditoria.registrar(
            actor_correo=actor_correo,
            evento='DOCENTE_CREADO',
            detalle={'correo': guardado.correo, 'sede_id': guardado.sede_id},
        )
        return guardado
