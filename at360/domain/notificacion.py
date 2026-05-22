from dataclasses import dataclass
from datetime import datetime


TIPOS_NOTIFICACION = {
    'nueva_alerta',
    'caso_escalado',
    'confirmacion_requerida',
    'handoff_pendiente',
    'revocacion_acceso',
}


@dataclass(frozen=True)
class Notificacion:
    id: int | None
    actor_id: int
    tipo: str
    titulo: str
    mensaje: str | None = None
    link: str | None = None
    leida: bool = False
    timestamp: datetime | None = None
