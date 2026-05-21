from at360.domain.grupo import GrupoAsignacion
from at360.domain.usuario import Usuario, NivelAcceso
from at360.ports.repositories import IGrupoRepository, IAlertaRepository


class PermisoDenegadoError(Exception):
    pass


class EstudianteNoEnGrupoError(Exception):
    pass


class EstudianteConAlertaActivaError(Exception):
    pass


class ListarGrupoUseCase:

    def __init__(self, repo: IGrupoRepository):
        self._repo = repo

    def ejecutar(self, docente: Usuario) -> list[GrupoAsignacion]:
        if docente.nivel_acceso != NivelAcceso.DOCENTE:
            raise PermisoDenegadoError('Solo docentes pueden consultar su grupo.')
        return self._repo.listar_por_docente(docente.id)


class ConfirmarGrupoUseCase:

    def __init__(self, repo: IGrupoRepository):
        self._repo = repo

    def ejecutar(self, docente: Usuario) -> list[GrupoAsignacion]:
        if docente.nivel_acceso != NivelAcceso.DOCENTE:
            raise PermisoDenegadoError('Solo docentes pueden confirmar su grupo.')
        return self._repo.confirmar_grupo(docente.id)


class RemoverEstudianteUseCase:

    def __init__(self, grupo_repo: IGrupoRepository, alerta_repo: IAlertaRepository):
        self._grupo_repo  = grupo_repo
        self._alerta_repo = alerta_repo

    def ejecutar(self, docente: Usuario, estudiante_id: int) -> GrupoAsignacion:
        if docente.nivel_acceso != NivelAcceso.DOCENTE:
            raise PermisoDenegadoError('Solo docentes pueden remover estudiantes de su grupo.')

        alertas = self._alerta_repo.listar_por_estudiante(estudiante_id)
        activas = [a for a in alertas if a.estado in ('activa', 'en_seguimiento')]
        if activas:
            raise EstudianteConAlertaActivaError(
                f'El estudiante {estudiante_id} tiene {len(activas)} alerta(s) activa(s). '
                'Resuélvalas antes de removerlo del grupo.'
            )

        return self._grupo_repo.remover_estudiante(docente.id, estudiante_id)
