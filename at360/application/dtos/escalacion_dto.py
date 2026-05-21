from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AlertaEscalacionDTO:
    alerta_id:            int
    nivel_riesgo:         str       # 'critico' | 'alto' | 'medio'
    docente_id:           int
    estudiante_id:        int
    referencia_timestamp: datetime  # timestamp alerta o último seguimiento, el más reciente
