from dataclasses import dataclass
from datetime import datetime

MODULOS_VALIDOS = {'MOD-01', 'MOD-02', 'MOD-03', 'MOD-04', 'MOD-05', 'MOD-06'}
ESTADOS_VALIDOS = {'activa', 'en_seguimiento', 'remitida', 'cerrada'}
NIVELES_RIESGO = {'critico', 'alto', 'medio'}


@dataclass(frozen=True)
class Alerta:
    id: int | None
    modulo: str           # MOD-01..MOD-06
    estado: str           # activa | en_seguimiento | remitida | cerrada
    nivel_riesgo: str     # critico | alto | medio (triage automatico)
    descripcion: str
    estudiante_id: int    # IntegerField — sin FK hasta HU-12
    docente_id: int       # IntegerField — sin FK hasta HU-12
    timestamp: datetime | None  # None antes de persistir; DB lo asigna
