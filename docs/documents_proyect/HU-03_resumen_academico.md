# HU-03 — Confirmación Activa de Vigencia de Grupo
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

Cuando un Docente es trasladado a mitad de semestre, técnicamente sigue teniendo acceso al sistema hasta que alguien lo desasigne manualmente. Si nadie lo hace, ese Docente puede seguir viendo alertas e información sensible de menores que ya no están bajo su cargo. Esto constituye una violación a la **Ley 1581 de 2012** (protección de datos personales de menores).

**HU-03** resuelve esto con un mecanismo de **confirmación periódica obligatoria**:

1. Cada **15 días** el Docente debe confirmar activamente que su lista de estudiantes es correcta y vigente.
2. Si no confirma en ese plazo, el sistema muestra un semáforo **rojo** y restringe el acceso a detalles de alertas.
3. Si detecta un estudiante que ya no está en su grupo, puede **removerlo** — siempre que ese estudiante no tenga alertas activas pendientes.

Esto implementa RF-11: *Ciclo de Vida de Vinculación — Mitigación de Privilegios Residuales*.

---

## 2. El concepto de semáforo

La lógica del semáforo vive en el **dominio puro**, sin Django ni base de datos:

```python
# at360/domain/grupo.py
DIAS_VIGENCIA = 15

@dataclass(frozen=True)
class GrupoAsignacion:
    confirmado_en:  datetime | None
    vigente_hasta:  datetime | None
    ...

    def confirmacion_vencida(self) -> bool:
        if not self.confirmado_en:
            return True
        return datetime.now(tz=timezone.utc) > self.confirmado_en + timedelta(days=DIAS_VIGENCIA)

    def semaforo(self) -> str:
        return 'rojo' if self.confirmacion_vencida() else 'verde'
```

| Estado | Condición | Consecuencia |
| --- | --- | --- |
| `verde` | Confirmado hace menos de 15 días | Acceso completo a detalles de alertas |
| `rojo` | Sin confirmar o confirmación vencida | Solo nombre y módulo visibles en alertas |

---

## 3. Los tres use cases

### ListarGrupoUseCase

`GET /api/v1/grupo/` — devuelve los estudiantes activos del Docente, cada uno con su semáforo calculado en tiempo real.

Solo accesible para Docentes (`nivel_acceso == 2`). El Coordinador no tiene "grupo propio" — él ve el listado global de alertas.

### ConfirmarGrupoUseCase

`POST /api/v1/grupo/confirmar/` — actualiza `confirmado_en = now()` y `vigente_hasta = now() + 15 días` para **todos** los estudiantes activos del Docente en un solo paso.

El Docente no confirma estudiante por estudiante — confirma que "toda mi lista es correcta". Si necesita remover a alguien, lo hace por separado.

### RemoverEstudianteUseCase

`POST /api/v1/grupo/remover/<estudiante_id>/` — marca la asignación como `activo=False`.

**Regla de negocio clave:** No se puede remover un estudiante que tenga alertas con estado `activa` o `en_seguimiento`. El protocolo SED exige que esas alertas se resuelvan primero antes de desasignar al responsable.

```python
alertas = self._alerta_repo.listar_por_estudiante(estudiante_id)
activas = [a for a in alertas if a.estado in ('activa', 'en_seguimiento')]
if activas:
    raise EstudianteConAlertaActivaError(...)
```

---

## 4. ¿Por qué la lógica del semáforo está en el dominio y no en la API?

Opción alternativa: calcular `semaforo` en la vista API al construir la respuesta JSON.

**Problema:** Eso mezcla lógica de negocio con lógica de presentación. Si mañana se necesita restringir acceso a alertas desde otro endpoint, habría que duplicar ese cálculo.

**Decisión:** `GrupoAsignacion.semaforo()` es un método de dominio. Cualquier capa que tenga una instancia de `GrupoAsignacion` puede calcular el estado sin importar Django ni la API.

---

## 5. Adaptación del stack: Django en vez de Supabase RLS

La descripción original de HU-03 en Taiga mencionaba implementar la restricción de acceso mediante **Supabase RLS** (`SET LOCAL app.current_user_id`). Eso corresponde al stack anterior (universidad con Supabase).

Nuestro stack actual es Django 6.0 + Neon PostgreSQL. La misma restricción se implementa con:
1. `IGrupoRepository.tiene_confirmacion_vigente(docente_id)` — consulta rápida a BD
2. Las vistas de alertas pueden llamar a este método antes de devolver detalles completos
3. Sin necesidad de configuración de RLS en la base de datos

---

## 6. Flujo completo de datos

### Listar grupo (GET /api/v1/grupo/)

```
Docente → HTTP GET
  → GrupoListView.get()
    → resolve_domain_user() → nivel_acceso == DOCENTE
      → ListarGrupoUseCase.ejecutar()
        → GrupoRepositorioDB.listar_por_docente(docente_id)
          → SELECT * FROM grupos WHERE docente_id=X AND activo=True
            → [GrupoAsignacion, GrupoAsignacion, ...]
              → .semaforo() calculado en cada instancia
  ← Response 200 con [{estudiante_id, nombre, semaforo: 'verde'|'rojo', ...}]
```

### Confirmar grupo (POST /api/v1/grupo/confirmar/)

```
Docente → HTTP POST
  → ConfirmarGrupoView.post()
    → ConfirmarGrupoUseCase.ejecutar()
      → GrupoRepositorioDB.confirmar_grupo(docente_id)
        → UPDATE grupos SET confirmado_en=now(), vigente_hasta=now()+15d
          WHERE docente_id=X AND activo=True
  ← Response 200 con grupo actualizado (todos semaforo='verde')
```

### Remover estudiante (POST /api/v1/grupo/remover/<id>/)

```
Docente → HTTP POST
  → RemoverEstudianteView.post()
    → RemoverEstudianteUseCase.ejecutar()
      → AlertaRepositorioDB.listar_por_estudiante(estudiante_id)
        → si hay alertas activas → Response 409 CONFLICT
        → si no hay alertas activas:
          → GrupoRepositorioDB.remover_estudiante(docente_id, estudiante_id)
            → UPDATE grupos SET activo=False WHERE ...
  ← Response 200 con asignación removida
```

---

## 7. Archivos creados y modificados

| Archivo | Qué hace |
| --- | --- |
| `at360/domain/grupo.py` | `GrupoAsignacion` dataclass + `semaforo()` + `confirmacion_vencida()` + `DIAS_VIGENCIA=15` |
| `at360/application/dtos/grupo_dto.py` | `RemoverEstudianteDTO` |
| `at360/application/use_cases/confirmar_grupo.py` | 3 use cases + excepciones de dominio |
| `at360/ports/repositories.py` | `IGrupoRepository` con 4 métodos abstractos |
| `at360/adapters/db/grupos/models.py` | `GrupoAsignacionORM` con 7 campos |
| `at360/adapters/db/grupos/grupo_db.py` | `GrupoRepositorioDB` — implementación concreta |
| `at360/adapters/db/grupos/apps.py` | `GruposConfig` AppConfig |
| `at360/adapters/db/grupos/migrations/0001_initial.py` | Migración inicial |
| `at360/adapters/api/grupos/grupo_api.py` | 3 vistas: `GrupoListView`, `ConfirmarGrupoView`, `RemoverEstudianteView` |
| `at360/adapters/api/grupos/urls.py` | 3 rutas del endpoint |
| `config/settings.py` | `'at360.adapters.db.grupos'` en `INSTALLED_APPS` |
| `config/urls.py` | `path('api/v1/grupo/', ...)` |
| `tests/hu03/test_confirmacion_grupo.py` | 17 tests de aceptación |

---

## 8. Modelo de datos

```python
# at360/adapters/db/grupos/models.py
class GrupoAsignacionORM(models.Model):
    docente_id       = IntegerField()
    estudiante_id    = IntegerField()
    nombre_estudiante = CharField(max_length=200)
    confirmado_en    = DateTimeField(null=True)   # None = nunca confirmado → semaforo rojo
    vigente_hasta    = DateTimeField(null=True)
    activo           = BooleanField(default=True)
    creado_en        = DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [['docente_id', 'estudiante_id']]
        ordering        = ['nombre_estudiante']
```

`unique_together` garantiza que un mismo estudiante no puede aparecer dos veces en el grupo del mismo docente.

---

## 9. Tests de aceptación — los 17 casos

### TestSemaforoDominio — 6 tests (puro, sin BD)

| Test | Qué verifica |
| --- | --- |
| `test_sin_confirmacion_semaforo_es_rojo` | `confirmado_en=None` → `'rojo'` |
| `test_confirmacion_reciente_semaforo_es_verde` | Confirmado hace 1 día → `'verde'` |
| `test_confirmacion_de_hace_14_dias_es_verde` | 14 días → aún vigente → `'verde'` |
| `test_confirmacion_de_hace_exactamente_15_dias_es_rojo` | 15 días + 1 segundo → `'rojo'` |
| `test_confirmacion_vencida_retorna_true` | 20 días → `confirmacion_vencida()` es `True` |
| `test_confirmacion_vigente_retorna_false` | 5 días → `confirmacion_vencida()` es `False` |

### TestListarGrupo — 3 tests

| Test | Qué verifica |
| --- | --- |
| `test_docente_lista_sus_estudiantes_activos` | Lista devuelve solo los activos del docente |
| `test_coordinador_no_puede_listar_grupo` | `PermisoDenegadoError` para nivel_acceso != DOCENTE |
| `test_lista_vacia_cuando_docente_no_tiene_estudiantes` | Sin estudiantes → lista vacía |

### TestConfirmarGrupo — 4 tests

| Test | Qué verifica |
| --- | --- |
| `test_confirmar_actualiza_confirmado_en` | Después de confirmar, `confirmado_en` no es None |
| `test_confirmar_actualiza_vigente_hasta_15_dias` | `vigente_hasta - confirmado_en == 15 días` |
| `test_confirmar_cambia_semaforo_de_rojo_a_verde` | Semáforo rojo pasa a verde tras confirmar |
| `test_coordinador_no_puede_confirmar_grupo` | `PermisoDenegadoError` |

### TestRemoverEstudiante — 4 tests

| Test | Qué verifica |
| --- | --- |
| `test_remover_estudiante_sin_alertas_activas` | `activo=False` tras remover |
| `test_remover_estudiante_con_alerta_activa_lanza_error` | `EstudianteConAlertaActivaError` si estado=`activa` |
| `test_remover_estudiante_con_alerta_en_seguimiento_lanza_error` | También bloquea con estado=`en_seguimiento` |
| `test_coordinador_no_puede_remover_estudiante` | `PermisoDenegadoError` |

---

## 10. ¿Qué quedó pendiente?

| Tarea | Responsable | Estado |
| --- | --- | --- |
| T-03.1 Backend (modelos, use cases, API) | Michael | **Completado** |
| T-03.2 Restricción de acceso a detalles de alertas cuando semáforo=rojo | Michael | Pendiente — depende de endpoint Docente para alertas |
| T-03.3 Notificación al Coordinador al remover estudiante (RF-11) | Michael | Pendiente Sprint 2 |
| T-03.4 Frontend: pantalla de confirmación de grupo con semáforo visual | Andrés | Pendiente |

---

## 11. Comandos git para esta HU

```bash
git checkout main
git pull origin main
git checkout -b feature/HU-03

git add at360/domain/grupo.py
git add at360/application/dtos/grupo_dto.py
git add at360/application/use_cases/confirmar_grupo.py
git add at360/ports/repositories.py
git add at360/adapters/db/grupos/
git add at360/adapters/api/grupos/
git add config/settings.py config/urls.py
git add tests/hu03/
git add docs/documents_proyect/HU-03_resumen_academico.md
git add docs/documents_proyect/HU-12_resumen_academico.md

git commit -m "feat(HU-03): confirmacion activa de vigencia de grupo (RF-11)"
git push -u origin feature/HU-03
```
