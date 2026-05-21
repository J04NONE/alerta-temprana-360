from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class TokenOTP:
    id:            int | None
    token_hash:    str       # SHA-256 hex del token raw — el raw JAMÁS se persiste (Ley 1581)
    estudiante_id: int       # IntegerField, sin FK hasta HU-12
    valid_until:   datetime
    usado:         bool

    def esta_vencido(self, ahora: datetime) -> bool:
        return ahora > self.valid_until


@dataclass(frozen=True)
class VinculoPadreEstudiante:
    id:            int | None
    padre_id:      int
    estudiante_id: int
    vinculado_en:  datetime
    activo:        bool = True
