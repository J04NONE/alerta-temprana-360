import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from at360.domain.vinculo import TokenOTP
from at360.ports.repositories import IOTPTokenRepository


@dataclass(frozen=True)
class GenerarOTPCommand:
    estudiante_id: int


class GenerarOTPHandler:
    OTP_VIGENCIA_HORAS = 72

    def __init__(self, otp_repo: IOTPTokenRepository):
        self._otp_repo = otp_repo

    def handle(self, command: GenerarOTPCommand) -> str:
        """Retorna el token raw — única vez que existe fuera del hash."""
        raw_token = secrets.token_urlsafe(16)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        valid_until = datetime.now(tz=timezone.utc) + timedelta(hours=self.OTP_VIGENCIA_HORAS)

        token_otp = TokenOTP(
            id=None,
            token_hash=token_hash,
            estudiante_id=command.estudiante_id,
            valid_until=valid_until,
            usado=False,
        )
        self._otp_repo.guardar(token_otp)
        return raw_token
