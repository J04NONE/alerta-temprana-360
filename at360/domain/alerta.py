from dataclasses import dataclass
from datetime import datetime


MODULOS_VALIDOS = {'MOD-01', 'MOD-02', 'MOD-03', 'MOD-04', 'MOD-05', 'MOD-06'}
ESTADOS_VALIDOS  = {'activa', 'en_seguimiento', 'remitida', 'cerrada', 'validada'}
ESTADOS_VALIDOS = {'activa', 'en_seguimiento', 'remitida', 'cerrada', 'validada'}
NIVELES_RIESGO  = {'critico', 'alto', 'medio'}
ESTADOS_NNA_VALIDOS = {'estable', 'alterado', 'riesgo_inminente'}


@dataclass(frozen=True)
class Alerta:
    id:                  int | None
    modulo:              str
    estado:              str
    nivel_riesgo:        str
    descripcion:         str          # Descripcion de Hechos (tiempo/modo/lugar)
    estudiante_id:       int
    docente_id:          int
    fecha_incidente:     datetime | None = None   # Cuando ocurrio el incidente
    estado_nna:          str | None = None        # 'estable', 'alterado', 'riesgo_inminente'
    testigos_evidencias: str | None = None
    registro_acciones:   str | None = None
    timestamp:              datetime | None = None
    checklist_sed:          dict | None = None
    ultimo_seguimiento_en:  datetime | None = None
