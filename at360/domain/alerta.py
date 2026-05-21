from dataclasses import dataclass
from datetime import datetime


MODULOS_VALIDOS = {'MOD-01', 'MOD-02', 'MOD-03', 'MOD-04', 'MOD-05', 'MOD-06'}
ESTADOS_VALIDOS = {'activa', 'en_seguimiento', 'remitida', 'cerrada'}
NIVELES_RIESGO  = {'critico', 'alto', 'medio'}


@dataclass(frozen=True)
class Alerta:
    id:            int | None
    modulo:        str
    estado:        str
    nivel_riesgo:  str
    descripcion:   str
    estudiante_id: int
    docente_id:    int
    timestamp:     datetime | None
