from dataclasses import dataclass
from enum import IntEnum


class NivelAcceso(IntEnum):
    ESTUDIANTE  = 1
    DOCENTE     = 2
    COORDINADOR = 3
    RECTOR      = 4
    ADMIN_TI    = 5


class RolUsuario:
    PADRE       = 'Padre'
    DOCENTE     = 'Docente'
    COORDINADOR = 'Coordinador'
    RECTOR      = 'Rector'
    ADMIN_TI    = 'AdminTI'


@dataclass(frozen=True)
class Usuario:
    id: int | None
    correo: str
    nombre_completo: str
    rol: str
    sede_id: int
    nivel_acceso: NivelAcceso
