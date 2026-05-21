from dataclasses import dataclass


@dataclass(frozen=True)
class RemoverEstudianteDTO:
    docente_id:    int
    estudiante_id: int
