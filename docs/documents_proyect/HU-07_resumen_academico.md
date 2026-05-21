# HU-07 — Triage Automático de Criticidad
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

Antes de HU-07, el Coordinador o Rector no tenía una vista centralizada de las alertas activas. Para saber cuáles eran más urgentes, tenía que abrirlas una por una y recordar cuáles había revisado.

**HU-07** resuelve dos problemas simultáneos:

1. **Triage automático:** Al registrar una alerta, el sistema asigna automáticamente su nivel de riesgo (`critico`, `alto`, `medio`) según el módulo de violación, sin depender del criterio personal del docente.
2. **Dashboard ordenado:** El Coordinador puede consultar todas las alertas activas ya ordenadas por criticidad — las más urgentes primero.

Esto implementa el RF-07 y la regla de negocio del protocolo SED: "las alertas de abuso sexual o conducta suicida siempre son críticas y deben atenderse primero."

---

## 2. ¿Qué es el TRIAGE_MAP y por qué está en la capa de aplicación?

### El mapa de criticidad

```python
# at360/application/use_cases/registrar_alerta.py
TRIAGE_MAP = {
    'MOD-01': 'critico',   # Abuso sexual / violencia física grave
    'MOD-02': 'alto',      # Accidentalidad en entorno escolar
    'MOD-03': 'critico',   # Conducta suicida / autolesión
    'MOD-04': 'alto',      # SPA (sustancias psicoactivas)
    'MOD-05': 'medio',     # Maternidad/paternidad temprana
    'MOD-06': 'medio',     # Dificultades de aprendizaje
}
```

### Por qué NO está en el dominio ni en la base de datos

| Opción considerada | Problema |
| --- | --- |
| En `domain/alerta.py` | El dominio no debe contener lógica de negocio procesable — solo estructura de datos y constantes inmutables |
| En la BD como tabla `modulo_criticidad` | Añade complejidad operacional sin beneficio: los niveles del protocolo SED son fijos por norma distrital, no cambian en runtime |
| En `application/use_cases/registrar_alerta.py` | **Correcto** — es política de negocio ejecutable. Si el protocolo SED cambia, se actualiza este único archivo |

La regla de arquitectura hexagonal aquí es: **el dominio describe el mundo, la capa de aplicación decide qué hacer en él.**

---

## 3. El endpoint GET /api/v1/alertas/ — ordenamiento por criticidad

### El problema de ordenar por cadena de texto

Los valores `'critico'`, `'alto'`, `'medio'` son strings. Si se ordena alfabéticamente, `'alto'` queda antes de `'critico'`, que es el orden equivocado.

### La solución: Case/When en SQL

Django permite inyectar lógica condicional directamente en la consulta SQL usando `Case` y `When`:

```python
# at360/adapters/db/alertas/alerta_db.py
from django.db.models import Case, IntegerField, Value, When

_ORDEN_CRITICIDAD = Case(
    When(nivel_riesgo='critico', then=Value(0)),
    When(nivel_riesgo='alto',    then=Value(1)),
    When(nivel_riesgo='medio',   then=Value(2)),
    default=Value(3),
    output_field=IntegerField(),
)
```

Esto genera SQL equivalente a:

```sql
CASE
  WHEN nivel_riesgo = 'critico' THEN 0
  WHEN nivel_riesgo = 'alto'    THEN 1
  WHEN nivel_riesgo = 'medio'   THEN 2
  ELSE 3
END
```

Luego el queryset anota cada fila con ese número calculado y ordena por él:

```python
def listar_activas_por_criticidad(self) -> list[Alerta]:
    qs = (
        AlertaORM.objects
        .filter(estado__in=['activa', 'en_seguimiento'])
        .annotate(orden=_ORDEN_CRITICIDAD)
        .order_by('orden', 'timestamp')
    )
    return [self._to_domain(o) for o in qs]
```

El segundo criterio de ordenamiento (`timestamp`) asegura que entre alertas del mismo nivel, aparece primero la más antigua — la que lleva más tiempo sin atención.

---

## 4. Control de acceso — ¿por qué solo Coordinador y Rector?

El endpoint de listado implementa RBAC (Role-Based Access Control) basado en `nivel_acceso`:

| Rol | nivel_acceso | ¿Puede ver listado? |
| --- | --- | --- |
| Docente | 2 | No — recibe 403 |
| Coordinador | 3 | Sí |
| Rector | 4 | Sí |
| AdminTI | 5 | Sí |

```python
# at360/adapters/api/alertas/alerta_api.py
class AlertaListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = resolve_domain_user(request.user)
        if usuario is None or usuario.nivel_acceso < NivelAcceso.COORDINADOR:
            return Response({'detail': '...'}, status=status.HTTP_403_FORBIDDEN)
        ...
```

El Docente puede **registrar** alertas (POST `/api/v1/alertas/registrar/`) pero no **listarlas todas** — solo el Coordinador tiene esa vista institucional.

---

## 5. Flujo completo de datos

### Al registrar una alerta (POST /api/v1/alertas/registrar/)

```
Docente → HTTP POST
  → RegistrarAlertaSerializer (valida campos requeridos)
    → RegistrarAlertaUseCase.ejecutar()
      → TRIAGE_MAP[dto.modulo] → nivel_riesgo asignado automáticamente
        → Alerta(modulo, nivel_riesgo='critico'|'alto'|'medio', ...)
          → AlertaRepositorioDB.guardar()
            → AlertaORM.save() → DB
  ← Response 201 con nivel_riesgo incluido
```

### Al consultar el dashboard (GET /api/v1/alertas/)

```
Coordinador → HTTP GET
  → AlertaListView.get()
    → resolve_domain_user() → nivel_acceso check >= 3
      → AlertaRepositorioDB.listar_activas_por_criticidad()
        → QuerySet con filter(activa|en_seguimiento) + annotate(orden) + order_by
          → SQL: SELECT ... ORDER BY CASE nivel_riesgo ... END, timestamp
            → [Alerta critico1, Alerta critico2, Alerta alto1, Alerta medio1, ...]
  ← Response 200 con lista ordenada
```

---

## 6. Archivos modificados

| Archivo | Qué cambió |
| --- | --- |
| `at360/ports/repositories.py` | Nuevo método abstracto `listar_activas_por_criticidad()` en `IAlertaRepository` |
| `at360/adapters/db/alertas/alerta_db.py` | Constante `_ORDEN_CRITICIDAD` (Case/When) + implementación del método |
| `at360/adapters/api/alertas/alerta_api.py` | Helper `_alerta_to_dict()` + clase `AlertaListView` |
| `at360/adapters/api/alertas/urls.py` | `path('')` ahora apunta a `AlertaListView` (antes no existía) |
| `tests/hu07/__init__.py` | Módulo vacío para que pytest encuentre el paquete |
| `tests/hu07/test_triage_criticidad.py` | 13 tests de aceptación (ver §7) |

---

## 7. Tests de aceptación — los 13 casos

### TestTriageAsignacionNivelRiesgo — 6 tests

Verifican que al hacer POST a `/api/v1/alertas/registrar/` con cada módulo, el `nivel_riesgo` devuelto en la respuesta 201 es el correcto según `TRIAGE_MAP`:

| Test | Módulo | Nivel esperado |
| --- | --- | --- |
| `test_mod01_abuso_es_critico` | MOD-01 | `critico` |
| `test_mod02_accidentalidad_es_alto` | MOD-02 | `alto` |
| `test_mod03_conducta_suicida_es_critico` | MOD-03 | `critico` |
| `test_mod04_spa_es_alto` | MOD-04 | `alto` |
| `test_mod05_maternidad_es_medio` | MOD-05 | `medio` |
| `test_mod06_aprendizaje_es_medio` | MOD-06 | `medio` |

### TestDashboardOrdenCriticidad — 7 tests

| Test | Qué verifica |
| --- | --- |
| `test_alertas_ordenadas_critico_alto_medio` | Lista devuelta en orden critico → alto → medio |
| `test_solo_alertas_activas_y_en_seguimiento_aparecen` | Las cerradas y remitidas NO aparecen |
| `test_multiples_criticas_ordenadas_por_timestamp` | Entre críticas, aparece primero la más antigua |
| `test_docente_no_puede_acceder_al_listado` | Docente recibe 403 |
| `test_sin_autenticacion_devuelve_401` | Sin token recibe 401 |
| `test_lista_vacia_cuando_no_hay_alertas_activas` | Sin alertas activas devuelve `[]`, no error |
| `test_respuesta_incluye_campos_clave_para_dashboard` | Respuesta contiene `id`, `modulo`, `nivel_riesgo`, `estado`, `estudiante_id`, `timestamp` |

---

## 8. Conceptos de arquitectura reforzados

### Port (Puerto)

`IAlertaRepository` en `at360/ports/repositories.py` es la interfaz que define **qué puede hacer** el repositorio. El Use Case solo conoce esta interfaz, nunca la implementación concreta.

### Adapter (Adaptador)

`AlertaRepositorioDB` en `at360/adapters/db/alertas/alerta_db.py` es la implementación concreta que sabe cómo hablar con Django ORM. Si el día de mañana se cambia a PostgreSQL con asyncpg, solo cambia este archivo.

### Regla de dependencia

```
domain/ ← application/ ← adapters/
```

- `registrar_alerta.py` (application) importa de `domain/` y `ports/` — ✅
- `alerta_db.py` (adapters/db) importa de `domain/` — ✅
- `alerta_api.py` (adapters/api) importa de `application/` y `ports/` — ✅
- **Ningún archivo de `domain/` importa de `adapters/`** — ✅ Zero-Django Policy

---

## 9. ¿Qué quedó pendiente?

| Tarea | Responsable | Estado |
| --- | --- | --- |
| T-07.1 Dashboard frontend con semáforo visual | Andrés | Pendiente |
| T-07.2 Endpoint + triage backend | Michael | **Completado** |
| Integración frontend ↔ GET `/api/v1/alertas/` | Andrés + Michael | Pendiente |

---

## 10. Comandos git para esta HU

```bash
# Desde main (asegurarse que está actualizado)
git checkout main
git pull origin main

# Crear rama para HU-07
git checkout -b feature/HU-07

# Agregar archivos modificados
git add at360/ports/repositories.py
git add at360/adapters/db/alertas/alerta_db.py
git add at360/adapters/api/alertas/alerta_api.py
git add at360/adapters/api/alertas/urls.py
git add tests/hu07/
git add docs/documents_proyect/HU-07_resumen_academico.md

# Commit
git commit -m "feat(HU-07): triage automatico de criticidad y endpoint dashboard

- TRIAGE_MAP en RegistrarAlertaUseCase asigna nivel_riesgo por modulo
- GET /api/v1/alertas/ devuelve alertas activas ordenadas por criticidad
- Case/When en SQL: critico=0, alto=1, medio=2, luego por timestamp
- Solo Coordinador/Rector (nivel_acceso >= 3) pueden acceder al listado
- 13 tests de aceptacion en tests/hu07/test_triage_criticidad.py

Closes #HU-07"

# Push y PR
git push -u origin feature/HU-07
```
