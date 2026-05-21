# HU-11 — Traspaso de Responsabilidad (Hand-off)
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

Cuando un Docente es trasladado o deja de ser el responsable de un estudiante que tiene **alertas activas**, el sistema (HU-03) bloquea la remoción directa. Sin un mecanismo de traspaso, el estudiante quedaría en un "limbo" — nadie claramente responsable, pero el Docente original aún atado al caso.

**HU-11** implementa el mecanismo formal de hand-off:

1. El Docente **inicia** un traspaso designando un receptor (otro Docente o el Coordinador).
2. El receptor **acepta** → el estudiante pasa automáticamente de un grupo al otro con registro de auditoría.
3. Si el receptor **rechaza** o **nadie responde en 48 horas** → se genera log de "Riesgo de Ruptura de Ruta" al Rector.

Esto implementa **RF-09** y la regla **RB-37**: *"El sistema bajo ningún escenario permitirá desvincular o archivar a un estudiante si posee una alerta abierta en MOD-01 o MOD-03".*

---

## 2. El concepto de expiración

La lógica de expiración vive en el **dominio puro**, sin Django:

```python
# at360/domain/handoff.py
HORAS_EXPIRACION = 48

@dataclass(frozen=True)
class TraspasoResponsabilidad:
    estado:    str   # 'pendiente' | 'aceptado' | 'rechazado' | 'expirado'
    creado_en: datetime
    ...

    def esta_expirado(self) -> bool:
        return datetime.now(tz=timezone.utc) > self.creado_en + timedelta(hours=HORAS_EXPIRACION)

    def puede_ser_respondido(self) -> bool:
        return self.estado == 'pendiente' and not self.esta_expirado()
```

| Estado | Condición | Consecuencia |
|---|---|---|
| `pendiente` | Recién creado, dentro de 48h | Receptor puede aceptar o rechazar |
| `aceptado` | Receptor aceptó | Estudiante transferido, auditoría registrada |
| `rechazado` | Receptor rechazó | Docente origen aún responsable |
| `expirado` | 48h sin respuesta | Log TRASPASO_EXPIRADO al Rector |

---

## 3. Los tres use cases

### IniciarTraspasoUseCase

`POST /api/v1/traspasos/` — Docente designa un receptor para la responsabilidad.

Solo para Docentes (`nivel_acceso == 2`). Verifica que el estudiante esté activo en su grupo.

### AceptarTraspasoUseCase

`POST /api/v1/traspasos/<id>/aceptar/` — La acción más importante.

Cuando el receptor acepta, el use case ejecuta **3 pasos atómicos** en orden:
1. `grupo_repo.remover_estudiante(origen_id, estudiante_id)` — cierra vínculo origen
2. `grupo_repo.crear_asignacion(receptor_id, estudiante_id, nombre)` — abre vínculo receptor (semáforo inicia en rojo — debe confirmar)
3. `auditoria_repo.registrar(evento='TRASPASO_ACEPTADO', ...)` — cadena de custodia

### RechazarTraspasoUseCase

`POST /api/v1/traspasos/<id>/rechazar/` — Receptor declina el caso.

El estudiante permanece con el Docente origen. El log registra el rechazo para trazabilidad.

También disponible: `GET /api/v1/traspasos/pendientes/` — lista los traspasos donde el usuario es el receptor designado.

---

## 4. Conexión con HU-03

`RemoverEstudianteUseCase` (HU-03) lanza `EstudianteConAlertaActivaError` cuando hay alertas activas. Ese bloqueo **no cambia en HU-11** — las dos HUs coexisten:

| Situación | Qué usar |
|---|---|
| Estudiante sin alertas activas | `RemoverEstudianteUseCase` directamente |
| Estudiante con alertas activas | Iniciar `TraspasoResponsabilidad` primero |

---

## 5. El nuevo método `crear_asignacion` en IGrupoRepository

`AceptarTraspasoUseCase` necesita asignar el estudiante al grupo del receptor. Se agregó un nuevo método abstracto a `IGrupoRepository`:

```python
@abstractmethod
def crear_asignacion(self, docente_id: int, estudiante_id: int, nombre_estudiante: str) -> GrupoAsignacion: ...
```

La implementación en `GrupoRepositorioDB` usa `update_or_create` para evitar conflictos con el `unique_together(docente_id, estudiante_id)` si el receptor ya tuvo ese estudiante antes:

```python
def crear_asignacion(self, docente_id, estudiante_id, nombre_estudiante):
    orm, _ = GrupoAsignacionORM.objects.update_or_create(
        docente_id=docente_id, estudiante_id=estudiante_id,
        defaults={'nombre_estudiante': nombre_estudiante, 'confirmado_en': None,
                  'vigente_hasta': None, 'activo': True},
    )
    return self._to_domain(orm)
```

El nuevo receptor empieza con `confirmado_en=None` → semáforo rojo hasta que confirme.

---

## 6. Expiración automática — management command

Equivalente al `check_escalamientos` de HU-10, se crea un comando Django:

```bash
python manage.py check_traspasos_expirados
```

Marca como `expirado` todo traspaso `pendiente` con más de 48h y registra `TRASPASO_EXPIRADO` en auditoría. En Railway se configura como Cron Job `0 * * * *` (cada hora).

---

## 7. Flujo completo de datos

### Iniciar traspaso (POST /api/v1/traspasos/)

```
Docente → HTTP POST {estudiante_id, docente_receptor_id}
  → IniciarTraspasoView
    → IniciarTraspasoUseCase.ejecutar()
      → grupo_repo.listar_por_docente() → verifica estudiante en grupo
      → traspaso_repo.crear_traspaso()
        → INSERT INTO traspasos (estado='pendiente')
  ← Response 201 {id, estado: 'pendiente', ...}
```

### Aceptar traspaso (POST /api/v1/traspasos/<id>/aceptar/)

```
Receptor → HTTP POST
  → AceptarTraspasoView
    → AceptarTraspasoUseCase.ejecutar()
      → traspaso_repo.buscar_por_id() → verifica receptor y estado
      → grupo_repo.remover_estudiante(origen) → activo=False en origen
      → grupo_repo.crear_asignacion(receptor) → activo=True en receptor
      → traspaso_repo.responder_traspaso('aceptado')
      → auditoria_repo.registrar(TRASPASO_ACEPTADO)
  ← Response 200 {estado: 'aceptado', respondido_en: ...}
```

### Rechazar traspaso (POST /api/v1/traspasos/<id>/rechazar/)

```
Receptor → HTTP POST
  → RechazarTraspasoView
    → RechazarTraspasoUseCase.ejecutar()
      → traspaso_repo.responder_traspaso('rechazado')
      → auditoria_repo.registrar(TRASPASO_RECHAZADO)
  ← Response 200 {estado: 'rechazado'}
```

---

## 8. Archivos creados y modificados

| Archivo | Qué hace |
|---|---|
| `at360/domain/handoff.py` | `TraspasoResponsabilidad` dataclass + `esta_expirado()` + `puede_ser_respondido()` |
| `at360/application/use_cases/traspaso_responsabilidad.py` | 3 use cases + 3 excepciones de dominio |
| `at360/ports/repositories.py` | `ITraspasoRepository` (5 métodos) + `crear_asignacion` en `IGrupoRepository` |
| `at360/adapters/db/traspasos/models.py` | `TraspasoResponsabilidadORM` con 8 campos |
| `at360/adapters/db/traspasos/traspaso_db.py` | `TraspasoRepositorioDB` — implementación concreta |
| `at360/adapters/db/traspasos/apps.py` | `TraspasoConfig` AppConfig |
| `at360/adapters/db/traspasos/migrations/0001_initial.py` | Migración inicial |
| `at360/adapters/db/traspasos/management/commands/check_traspasos_expirados.py` | Cron command de expiración |
| `at360/adapters/db/grupos/grupo_db.py` | Nuevo método `crear_asignacion` |
| `at360/adapters/api/traspasos/traspaso_api.py` | 4 vistas HTTP |
| `at360/adapters/api/traspasos/urls.py` | 4 rutas del endpoint |
| `config/settings.py` | `'at360.adapters.db.traspasos'` en `INSTALLED_APPS` |
| `config/urls.py` | `path('api/v1/traspasos/', ...)` |
| `tests/hu11/test_traspaso_responsabilidad.py` | 16 tests de aceptación |

---

## 9. Modelo de datos

```python
class TraspasoResponsabilidadORM(models.Model):
    estudiante_id       = IntegerField()
    nombre_estudiante   = CharField(max_length=200)
    docente_origen_id   = IntegerField()
    docente_receptor_id = IntegerField()
    estado              = CharField(choices=['pendiente','aceptado','rechazado','expirado'])
    creado_en           = DateTimeField(auto_now_add=True)
    respondido_en       = DateTimeField(null=True)
```

No hay `unique_together` aquí porque un mismo par puede tener múltiples traspasos a lo largo del tiempo (auditoría histórica).

---

## 10. Tests de aceptación — los 16 casos

### TestDominioTraspaso — 3 tests (puro, sin BD)

| Test | Qué verifica |
|---|---|
| `test_traspaso_nuevo_estado_es_pendiente` | Estado inicial es 'pendiente', puede ser respondido |
| `test_traspaso_vencido_esta_expirado` | 49h → `esta_expirado()=True`, `puede_ser_respondido()=False` |
| `test_traspaso_reciente_no_esta_expirado` | 24h → `esta_expirado()=False` |

### TestIniciarTraspaso — 4 tests

| Test | Qué verifica |
|---|---|
| `test_docente_puede_iniciar_traspaso` | Flujo normal → estado pendiente |
| `test_coordinador_no_puede_iniciar_traspaso` | `PermisoDenegadoError` |
| `test_estudiante_no_en_grupo_lanza_error` | `EstudianteNoEnGrupoError` |
| `test_traspaso_almacena_nombre_estudiante` | nombre_estudiante viene del grupo |

### TestAceptarTraspaso — 5 tests

| Test | Qué verifica |
|---|---|
| `test_receptor_acepta_traspaso` | estado='aceptado' |
| `test_aceptar_transfiere_estudiante_al_receptor` | origen pierde estudiante, receptor lo gana |
| `test_aceptar_registra_log_auditoria` | evento TRASPASO_ACEPTADO registrado |
| `test_receptor_equivocado_no_puede_aceptar` | `PermisoDenegadoError` |
| `test_aceptar_traspaso_ya_aceptado_lanza_error` | `TraspasoNoAceptableError` |

### TestRechazarTraspaso — 4 tests

| Test | Qué verifica |
|---|---|
| `test_receptor_rechaza_traspaso` | estado='rechazado' |
| `test_rechazar_registra_log_auditoria` | evento TRASPASO_RECHAZADO registrado |
| `test_receptor_equivocado_no_puede_rechazar` | `PermisoDenegadoError` |
| `test_rechazar_traspaso_ya_respondido_lanza_error` | `TraspasoNoAceptableError` |

---
