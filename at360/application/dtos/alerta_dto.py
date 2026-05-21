from dataclasses import dataclass


@dataclass(frozen=True)
class AlertaDTO:
    modulo:        str
    descripcion:   str
    estudiante_id: int
