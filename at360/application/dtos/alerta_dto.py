from dataclasses import dataclass


@dataclass
class AlertaDTO:
    modulo: str
    descripcion: str
    estudiante: object
