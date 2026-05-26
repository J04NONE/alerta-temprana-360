from at360.domain.grupo import GrupoAsignacion
from at360.domain.usuario import Usuario, NivelAcceso
from at360.ports.repositories import IGrupoRepository, IAlertaRepository, ITraspasoRepository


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
        if docente.nivel_acceso < NivelAcceso.DOCENTE:
            raise PermisoDenegadoError('Solo docentes o roles superiores pueden consultar su grupo.')
        return self._repo.listar_por_docente(docente.id)


class ConfirmarGrupoUseCase:

    def __init__(self, repo: IGrupoRepository):
        self._repo = repo

    def ejecutar(self, docente: Usuario) -> list[GrupoAsignacion]:
        if docente.nivel_acceso < NivelAcceso.DOCENTE:
            raise PermisoDenegadoError('Solo docentes o roles superiores pueden confirmar su grupo.')
        return self._repo.confirmar_grupo(docente.id)


class RemoverEstudianteUseCase:

    def __init__(
        self,
        grupo_repo: IGrupoRepository,
        alerta_repo: IAlertaRepository,
        traspaso_repo: ITraspasoRepository | None = None,
    ):
        self._grupo_repo    = grupo_repo
        self._alerta_repo   = alerta_repo
        self._traspaso_repo = traspaso_repo

    def ejecutar(self, docente: Usuario, estudiante_id: int) -> GrupoAsignacion:
        if docente.nivel_acceso != NivelAcceso.DOCENTE:
            raise PermisoDenegadoError('Solo docentes pueden remover estudiantes de su grupo.')

        alertas = self._alerta_repo.listar_por_estudiante(estudiante_id)
        activas = [a for a in alertas if a.estado in ('activa', 'en_seguimiento')]
        if activas:
            if self._traspaso_repo and self._traspaso_repo.tiene_traspaso_pendiente(estudiante_id):
                raise EstudianteConAlertaActivaError(
                    'El estudiante tiene un traspaso de responsabilidad pendiente de aceptación. '
                    'Espere a que el receptor lo acepte antes de retirar al estudiante del grupo.'
                )
            raise EstudianteConAlertaActivaError(
                f'El estudiante {estudiante_id} tiene {len(activas)} alerta(s) activa(s). '
                'Inicie un traspaso de responsabilidad antes de retirarlo del grupo.'
            )

        return self._grupo_repo.remover_estudiante(docente.id, estudiante_id)
