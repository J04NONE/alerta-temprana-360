import hashlib
import json
from datetime import datetime, timezone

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
ESTADOS_VALIDABLES = {'activa', 'en_seguimiento', 'remitida'}


class RegistrarLogValidacionUseCase:

    def __init__(
        self,
        alerta_repo: IAlertaRepository,
        auditoria_repo: IAuditoriaRepository,
    ):
        self._alerta_repo = alerta_repo
        self._auditoria_repo = auditoria_repo

    def ejecutar(self, alerta_id: int, coordinador: Usuario, pin_hash: str) -> dict:

        try:
            alerta = self._alerta_repo.buscar_por_id(alerta_id)
        except Exception as e:
            raise ValueError(f'Alerta {alerta_id} no encontrada.') from e

        if alerta.estado not in ESTADOS_VALIDABLES:
            raise ValueError(
                f'Solo se pueden validar alertas activas o en seguimiento. '
                f'Estado actual: {alerta.estado}'
            )

        contenido_aprobado = {
            'alerta_id': alerta.id,
            'modulo': alerta.modulo,
            'nivel_riesgo': alerta.nivel_riesgo,
            'descripcion': alerta.descripcion,
            'estudiante_id': alerta.estudiante_id,
            'docente_id': alerta.docente_id,
            'timestamp': str(alerta.timestamp),
            'aprobado_por': coordinador.correo,
            'aprobado_en': str(datetime.now(tz=timezone.utc)),
            'pin_hash': pin_hash,
        }

        contenido_str = json.dumps(contenido_aprobado, ensure_ascii=False, sort_keys=True)
        hash_sha256 = hashlib.sha256(contenido_str.encode('utf-8')).hexdigest()

        self._alerta_repo.actualizar_estado(alerta_id, 'validada')

        self._auditoria_repo.registrar(
            actor_correo=coordinador.correo,
            evento='ALERTA_VALIDADA',
            detalle={
                **contenido_aprobado,
                'hash_sha256': hash_sha256,
            },
        )

        return {
            'exito': True,
            'hash_sha256': hash_sha256,
            'mensaje': 'Alerta validada correctamente.',
        }
            'alerta_id': alerta_id,
            'hash_sha256': hash_sha256,
            'mensaje': 'Alerta validada y despacho externo habilitado.',
        }
