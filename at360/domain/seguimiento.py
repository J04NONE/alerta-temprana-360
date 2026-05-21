from dataclasses import dataclass
from datetime import datetime


TIPOS_INTERVENCION = {'llamada', 'reunion', 'citacion'}


@dataclass(frozen=True)
class Seguimiento:
    id:                 int | None
    alerta_id:          int
    actor_id:           int
    tipo_intervencion:  str
    observaciones:      str
    timestamp:          datetime | None
