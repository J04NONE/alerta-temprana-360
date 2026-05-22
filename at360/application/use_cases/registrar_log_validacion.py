import hashlib

from at360.domain.alerta import Alerta
from at360.domain.usuario import Usuario
from at360.ports.repositories import IAlertaRepository, IAuditoriaRepository


class RegistrarLogValidacionUseCase:

    def __init__(self, alerta_repo: IAlertaRepository, auditoria_repo: IAuditoriaRepository):
        self.alerta_repo = alerta_repo
        self.auditoria_repo = auditoria_repo

    def ejecutar(self, alerta_id: int, coordinador: Usuario) -> dict:
        alerta = self.alerta_repo.buscar_por_id(alerta_id)

        if alerta.estado in ('cerrada', 'validada'):
            raise ValueError(
                f'La alerta esta {alerta.estado}. Solo se pueden validar alertas activas o en seguimiento.'
            )

        raw = f'{alerta.id}|{alerta.descripcion}|{alerta.estudiante_id}|{alerta.docente_id}|{alerta.timestamp}'
        hash_sha256 = hashlib.sha256(raw.encode('utf-8')).hexdigest()

        self.alerta_repo.actualizar_estado(alerta_id, 'validada')

        self.auditoria_repo.registrar(
            actor_correo=coordinador.correo,
            evento='ALERTA_VALIDADA',
            detalle={
                'hash_sha256': hash_sha256,
                'alerta_id': alerta_id,
                'coordinador_id': coordinador.id,
            },
        )

        return {
            'exito': True,
            'hash_sha256': hash_sha256,
            'mensaje': 'Alerta validada correctamente.',
        }
