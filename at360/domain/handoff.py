from dataclasses import dataclass
from datetime import datetime, timezone, timedelta


HORAS_EXPIRACION = 48


@dataclass(frozen=True)
class TraspasoResponsabilidad:
    id:                   int | None
    estudiante_id:        int
    nombre_estudiante:    str
    docente_origen_id:    int
    docente_receptor_id:  int
    estado:               str   # pendiente | aceptado | rechazado | expirado
    creado_en:            datetime
    respondido_en:        datetime | None = None

    def esta_expirado(self) -> bool:
        return datetime.now(tz=timezone.utc) > self.creado_en + timedelta(hours=HORAS_EXPIRACION)

    def puede_ser_respondido(self) -> bool:
        return self.estado == 'pendiente' and not self.esta_expirado()
