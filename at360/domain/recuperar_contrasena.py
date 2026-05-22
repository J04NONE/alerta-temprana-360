from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class TokenReset:
    id:        int | None
    correo:    str
    token_hash: str
    creado_en: datetime | None
    expira_en: datetime
    usado:     bool

    def esta_vencido(self, ahora: datetime) -> bool:
        return ahora > self.expira_en
