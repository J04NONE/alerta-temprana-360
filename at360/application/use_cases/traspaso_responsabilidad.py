from at360.domain.handoff import TraspasoResponsabilidad
from at360.domain.usuario import Usuario, NivelAcceso
from at360.ports.repositories import ITraspasoRepository, IGrupoRepository, IAuditoriaRepository


class PermisoDenegadoError(Exception):
    pass


class EstudianteNoEnGrupoError(Exception):
    pass


class TraspasoNoAceptableError(Exception):
    pass


class IniciarTraspasoUseCase:

    def __init__(self, traspaso_repo: ITraspasoRepository, grupo_repo: IGrupoRepository):
        self._traspaso_repo = traspaso_repo
        self._grupo_repo    = grupo_repo

    def ejecutar(
        self,
        docente: Usuario,
        estudiante_id: int,
        docente_receptor_id: int,
    ) -> TraspasoResponsabilidad:
        if docente.nivel_acceso < NivelAcceso.DOCENTE:
            raise PermisoDenegadoError('Solo un Docente o rol superior puede iniciar un traspaso.')

        asignaciones = self._grupo_repo.listar_por_docente(docente.id)
        asignacion = next((a for a in asignaciones if a.estudiante_id == estudiante_id), None)
        if not asignacion:
            raise EstudianteNoEnGrupoError(
                f'El estudiante {estudiante_id} no pertenece a tu grupo activo.'
            )

        return self._traspaso_repo.crear_traspaso(
            estudiante_id       = estudiante_id,
            nombre_estudiante   = asignacion.nombre_estudiante,
            docente_origen_id   = docente.id,
            docente_receptor_id = docente_receptor_id,
        )


class AceptarTraspasoUseCase:

    def __init__(
        self,
        traspaso_repo:  ITraspasoRepository,
        grupo_repo:     IGrupoRepository,
        auditoria_repo: IAuditoriaRepository,
    ):
        self._traspaso_repo  = traspaso_repo
        self._grupo_repo     = grupo_repo
        self._auditoria_repo = auditoria_repo

    def ejecutar(self, receptor: Usuario, traspaso_id: int) -> TraspasoResponsabilidad:
        traspaso = self._traspaso_repo.buscar_por_id(traspaso_id)

        if receptor.id != traspaso.docente_receptor_id:
            raise PermisoDenegadoError('Solo el receptor designado puede aceptar este traspaso.')

        if not traspaso.puede_ser_respondido():
            raise TraspasoNoAceptableError(
                f'El traspaso no puede ser aceptado en estado "{traspaso.estado}".'
            )

        # Transferencia: cierra vínculo origen, abre vínculo receptor
        self._grupo_repo.remover_estudiante(traspaso.docente_origen_id, traspaso.estudiante_id)
        self._grupo_repo.crear_asignacion(
            docente_id        = receptor.id,
            estudiante_id     = traspaso.estudiante_id,
            nombre_estudiante = traspaso.nombre_estudiante,
        )

        traspaso_aceptado = self._traspaso_repo.responder_traspaso(traspaso_id, 'aceptado')

        self._auditoria_repo.registrar(
            actor_correo = receptor.correo,
            evento       = 'TRASPASO_ACEPTADO',
            detalle      = {
                'traspaso_id':          traspaso_id,
                'estudiante_id':        traspaso.estudiante_id,
                'docente_origen_id':    traspaso.docente_origen_id,
                'docente_receptor_id':  receptor.id,
            },
        )

        return traspaso_aceptado


class RechazarTraspasoUseCase:

    def __init__(self, traspaso_repo: ITraspasoRepository, auditoria_repo: IAuditoriaRepository):
        self._traspaso_repo  = traspaso_repo
        self._auditoria_repo = auditoria_repo

    def ejecutar(self, receptor: Usuario, traspaso_id: int) -> TraspasoResponsabilidad:
        traspaso = self._traspaso_repo.buscar_por_id(traspaso_id)

        if receptor.id != traspaso.docente_receptor_id:
            raise PermisoDenegadoError('Solo el receptor designado puede rechazar este traspaso.')

        if not traspaso.puede_ser_respondido():
            raise TraspasoNoAceptableError(
                f'El traspaso no puede ser rechazado en estado "{traspaso.estado}".'
            )

        traspaso_rechazado = self._traspaso_repo.responder_traspaso(traspaso_id, 'rechazado')

        self._auditoria_repo.registrar(
            actor_correo = receptor.correo,
            evento       = 'TRASPASO_RECHAZADO',
            detalle      = {
                'traspaso_id':         traspaso_id,
                'estudiante_id':       traspaso.estudiante_id,
                'docente_origen_id':   traspaso.docente_origen_id,
                'docente_receptor_id': receptor.id,
            },
        )

        return traspaso_rechazado
