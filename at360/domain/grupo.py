from dataclasses import dataclass
from datetime import datetime, timezone, timedelta


DIAS_VIGENCIA = 15


@dataclass(frozen=True)
class GrupoAsignacion:
    id:               int | None
    docente_id:       int
    estudiante_id:    int
    nombre_estudiante: str
    confirmado_en:    datetime | None
    vigente_hasta:    datetime | None
    activo:           bool

    def confirmacion_vencida(self) -> bool:
        if not self.confirmado_en:
            return True
        return datetime.now(tz=timezone.utc) > self.confirmado_en + timedelta(days=DIAS_VIGENCIA)

    def semaforo(self) -> str:
        return 'rojo' if self.confirmacion_vencida() else 'verde'
