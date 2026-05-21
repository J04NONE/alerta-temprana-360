from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AlertaDTO:
    modulo:              str
    descripcion:         str
    estudiante_id:       int
    fecha_incidente:     datetime | None = None
    estado_nna:          str | None = None
    testigos_evidencias: str | None = None
    registro_acciones:   str | None = None
