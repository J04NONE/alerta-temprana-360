# HU-09 — Registrar Intervención en Bitácora de Seguimiento

**Épica:** 3 — Seguimiento y Continuidad de Casos
**RF:** RF-05
**Sprint:** 1
**Story Points:** 3 (Taiga muestra 12 — discrepancia con spec interna)
**Prioridad:** Must Have
**Stack:** Django 6.0 + DRF + PostgreSQL (Neon)

---

## Historia de Usuario

**Como** Docente o Coordinador,
**quiero** registrar cada intervención realizada sobre un caso activo (llamada, reunión, citación),
**para** mantener un historial inmutable que demuestre el acompañamiento institucional y proteja a la institución legalmente bajo la Ley 1620 de 2013.

---

## Regla de Negocio Crítica: Inmutabilidad

Los registros de bitácora son **inmutables por diseño legal**. Una vez guardados:

- NO pueden editarse ni eliminarse
- El endpoint solo expone `POST` — no existe `PUT`, `PATCH` ni `DELETE`
- El `timestamp` lo asigna el servidor mediante `auto_now_add=True` (nunca el cliente)

Esta propiedad protege a la institución en procesos legales bajo la Ley 1620 de 2013 (convivencia escolar).

---

## Criterios de Aceptación (Gherkin)

```gherkin
Dado que un Docente tiene una alerta activa asignada
Cuando registra una entrada con tipo "llamada"
  y observaciones "Se contactó al padre. Confirmó conocimiento de la situación."
Entonces el sistema guarda la entrada con timestamp del servidor (no del cliente)
Y el estado de la alerta cambia a "en_seguimiento"
Y el Coordinador puede ver la entrada inmediatamente

Dado que el Docente intenta editar una entrada guardada
Cuando intenta modificarla mediante PUT o PATCH
Entonces el sistema rechaza con HTTP 405 Method Not Allowed
Y el registro original no es modificado

Dado que un usuario con rol Padre intenta registrar un seguimiento
Cuando intenta POST /api/v1/alertas/{id}/seguimientos/
Entonces el sistema rechaza con HTTP 403 Forbidden
```

---

## Diseño Técnico — Arquitectura Hexagonal

### Capas implementadas

```
domain/
  seguimiento.py          → Seguimiento (dataclass frozen=True) + TIPOS_INTERVENCION

ports/
  repositories.py         → ISeguimientoRepository (guardar, listar_por_alerta)
                          → IAlertaRepository ampliado: + actualizar_estado()

application/
  dtos/seguimiento_dto.py → SeguimientoDTO (alerta_id, tipo_intervencion, observaciones)
  use_cases/
    registrar_seguimiento.py → RegistrarSeguimientoUseCase
                             → TipoIntervencionInvalidoError
                             → AlertaNoEncontradaError

adapters/db/seguimientos/
  models.py          → SeguimientoORM (alerta_id, actor_id, tipo_intervencion,
                                        observaciones, timestamp auto_now_add)
  repositories.py    → DjangoSeguimientoRepository
  migrations/        → 0001_initial.py

adapters/api/seguimientos/
  serializers.py     → RegistrarSeguimientoSerializer (ChoiceField desde dominio)
  views.py           → SeguimientoCreateView (solo POST)
  urls.py            → POST /api/v1/alertas/<id>/seguimientos/
```

### Zero-Django Policy respetada

`domain/`, `ports/`, `application/` no contienen ningún import de `django.*` ni `rest_framework.*`. Las dependencias fluyen únicamente hacia adentro: `adapters → ports → domain`.

### Invariantes de dominio

| Invariante | Dónde se valida |
| --- | --- |
| `tipo_intervencion` ∈ {llamada, reunion, citacion} | Use Case + Serializer (doble barrera) |
| `observaciones` no vacío, min 10 chars | Serializer DRF |
| `timestamp` asignado por servidor | ORM `auto_now_add=True` |
| Solo rol Docente o Coordinador | View (antes de invocar Use Case) |
| `alerta_id` debe existir | Use Case → `buscar_por_id` |
| Alerta pasa a `en_seguimiento` si estaba `activa` | Use Case (side-effect controlado) |

---

## Endpoint

```
POST /api/v1/alertas/{alerta_id}/seguimientos/
Authorization: Bearer <JWT>

Body:
{
  "tipo_intervencion": "llamada" | "reunion" | "citacion",
  "observaciones": "Texto de mínimo 10 caracteres."
}

Response 201:
{
  "id": 1,
  "alerta_id": 5,
  "actor_id": 3,
  "tipo_intervencion": "llamada",
  "observaciones": "Se contactó al padre. Confirmó conocimiento.",
  "timestamp": "2026-05-20T14:30:00Z"
}

Errores:
  400 — tipo_intervencion inválido / observaciones vacías
  401 — sin JWT
  403 — rol no autorizado (Padre, Estudiante)
  404 — alerta_id no existe
```

---

## Tests

### Dominio (`tests/hu09/test_domain_seguimiento.py`) — 10 tests

| Test | Descripción |
| --- | --- |
| `test_tipos_validos_incluyen_los_tres_del_spec` | TIPOS_INTERVENCION tiene {llamada, reunion, citacion} |
| `test_tipo_invalido_lanza_error` | tipo='email' → TipoIntervencionInvalidoError |
| `test_tipo_vacio_lanza_error` | tipo='' → TipoIntervencionInvalidoError |
| `test_seguimiento_guarda_con_timestamp` | timestamp no es None tras guardar |
| `test_seguimiento_guarda_con_id` | id asignado por repositorio |
| `test_seguimiento_preserva_actor_id` | actor_id = docente.id |
| `test_alerta_activa_pasa_a_en_seguimiento` | estado cambia de 'activa' a 'en_seguimiento' |
| `test_alerta_en_seguimiento_no_cambia_estado` | estado ya 'en_seguimiento' → no muta |
| `test_alerta_inexistente_lanza_error` | alerta_id=999 → AlertaNoEncontradaError |

### Aceptación (`tests/hu09/test_seguimiento_api.py`) — 9 tests

| Test | HTTP | Descripción |
| --- | --- | --- |
| `test_docente_registra_seguimiento_exitoso` | 201 | Flujo nominal, timestamp presente |
| `test_seguimiento_cambia_estado_alerta_a_en_seguimiento` | 201 | Estado en BD actualizado |
| `test_coordinador_puede_registrar_seguimiento` | 201 | Rol Coordinador autorizado |
| `test_tipo_reunion_es_valido` | 201 | tipo='reunion' aceptado |
| `test_tipo_citacion_es_valido` | 201 | tipo='citacion' aceptado |
| `test_observaciones_vacias_devuelve_400` | 400 | Sin registro parcial en BD |
| `test_tipo_invalido_devuelve_400` | 400 | tipo='email' rechazado |
| `test_alerta_inexistente_devuelve_404` | 404 | alerta_id=99999 |
| `test_sin_autenticacion_devuelve_401` | 401 | Sin JWT |
| `test_padre_no_puede_registrar_seguimiento` | 403 | Rol Padre denegado |

---

## Impacto en archivos existentes

| Archivo | Cambio |
| --- | --- |
| `at360/ports/repositories.py` | + `ISeguimientoRepository`, + `actualizar_estado` en `IAlertaRepository` |
| `at360/adapters/db/alertas/alerta_db.py` | Implementa `actualizar_estado` |
| `tests/hu05/test_domain_alerta.py` | `AlertaRepoEnMemoria` implementa nuevo método `actualizar_estado` |
| `config/settings.py` | `INSTALLED_APPS` += `'at360.adapters.db.seguimientos'` |
| `config/urls.py` | + `api/v1/alertas/<alerta_id>/seguimientos/` |

---

## Pendiente — HU-09 no implementado aún (bloqueado)

| Tarea | Motivo del bloqueo |
| --- | --- |
| GET historial de seguimientos | Requiere RLS docente-estudiante (HU-12) para filtrar por sede/docente |
| Validar que alerta pertenece al docente que registra | Requiere tabla de asignación docente-estudiante (HU-12) |
| Notificar al Coordinador cuando se registra seguimiento crítico | Pendiente — requiere servicio de notificaciones (ver DT-01 y ADR-001: Sin Celery) |

El seguimiento se puede registrar hoy sin RLS porque el docente ya autenticado actúa sobre alertas identificadas por ID — la validación completa llega con HU-12.
