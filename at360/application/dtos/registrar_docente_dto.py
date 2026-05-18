from dataclasses import dataclass


@dataclass
class RegistrarDocenteDTO:
    correo: str
    nombre_completo: str
    sede_id: int
