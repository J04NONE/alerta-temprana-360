import hashlib
import json
from datetime import datetime, timezone

from at360.domain.alerta import Alerta
from at360.domain.usuario import Usuario
from at360.ports.repositories import IAlertaRepository, IAuditoriaRepository


ESTADOS_VALIDABLES = {'activa', 'en_seguimiento', 'remitida'}


class RegistrarLogValidacionUseCase:

    def __init__(
        self,
        alerta_repo: IAlertaRepository,
        auditoria_repo: IAuditoriaRepository,
    ):
        self._alerta_repo    = alerta_repo
        self._auditoria_repo = auditoria_repo

    def ejecutar(self, alerta_id: int, coordinador: Usuario, pin: str) -> dict:

        # Buscar la alerta — lanza ValueError si no existe
        try:
            alerta = self._alerta_repo.buscar_por_id(alerta_id)
        except Exception as e:
            raise ValueError(f'Alerta {alerta_id} no encontrada.') from e

        # Bug 8 fix: validar estado previo
        if alerta.estado not in ESTADOS_VALIDABLES:
            raise ValueError(
                f'Solo se pueden validar alertas activas o en seguimiento. '
                f'Estado actual: {alerta.estado}'
            )

        # Construir contenido aprobado
        contenido_aprobado = {
            'alerta_id':    alerta.id,
            'modulo':       alerta.modulo,
            'nivel_riesgo': alerta.nivel_riesgo,
            'descripcion':  alerta.descripcion,
            'estudiante_id': alerta.estudiante_id,
            'docente_id':   alerta.docente_id,
            'timestamp':    str(alerta.timestamp),
            'aprobado_por': coordinador.correo,
            'aprobado_en':  str(datetime.now(tz=timezone.utc)),
        }

        # Generar hash SHA-256
        contenido_str = json.dumps(contenido_aprobado, ensure_ascii=False, sort_keys=True)
        hash_sha256   = hashlib.sha256(contenido_str.encode('utf-8')).hexdigest()

        # Cambiar estado a validada
        self._alerta_repo.actualizar_estado(alerta_id, 'validada')

        # Registrar log de auditoría
        self._auditoria_repo.registrar(
            actor_correo = coordinador.correo,
            evento       = 'ALERTA_VALIDADA',
            detalle      = {
                **contenido_aprobado,
                'hash_sha256': hash_sha256,
            },
        )

        return {
            'exito':       True,
            'alerta_id':   alerta_id,
            'hash_sha256': hash_sha256,
            'mensaje':     'Alerta validada y despacho externo habilitado.',
        }
            'exito':       True,
            'alerta_id':   alerta_id,
            'hash_sha256': hash_sha256,
            'mensaje':     'Alerta validada y despacho externo habilitado.',
        }
