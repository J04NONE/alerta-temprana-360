from dataclasses import dataclass


@dataclass(frozen=True)
class SeguimientoDTO:
    alerta_id:         int
    tipo_intervencion: str
    observaciones:     str
