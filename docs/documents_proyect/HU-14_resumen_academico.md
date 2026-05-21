# HU-14 — Consultar el Historial 360 de un Estudiante
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.  
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

El **Coordinador de Convivencia** necesita ver el historial consolidado de alertas y seguimientos de un estudiante en una sola vista. Sin embargo, no todos los actores del sistema pueden ver lo mismo:

- Un **Coordinador** puede ver todo: alertas activas, cerradas, seguimientos y observaciones detalladas.
- Un **Docente** solo puede ver las alertas que él mismo registró sobre ese estudiante.
- Un **Padre** solo puede ver el estado actual de las alertas abiertas de su hijo, sin las descripciones detalladas de los incidentes.

Además, **cada consulta debe quedar registrada** en el log de auditoría del sistema.

El resultado son dos implementaciones:
- `GET /api/v1/estudiantes/{id}/historial/` — endpoint con filtro RBAC
- Registro automático en `LogAuditoriaORM` por cada acceso

---

## 2. Concepto clave: RBAC (Control de Acceso Basado en Roles)

**RBAC** significa "Role-Based Access Control". En lugar de preguntar "¿quién eres?", el sistema pregunta "¿qué rol tienes y qué te está permitido hacer?".

```
                ┌─────────────────────────────────────────┐
                │     GET /api/v1/estudiantes/77/historial/ │
                └──────────────────┬──────────────────────┘
                                   │
                    ┌──────────────▼──────────────┐
                    │  ¿Qué rol tiene el actor?   │
                    └──────┬──────────┬───────────┘
                           │          │          │
                    Coordinador    Docente      Padre
                           │          │          │
                    ┌──────▼──┐ ┌────▼────┐ ┌──▼──────────────┐
                    │ TODAS   │ │ SOLO    │ │ ALERTAS ABIERTAS│
                    │ las     │ │ las     │ │ (sin descripción│
                    │ alertas │ │ propias │ │  ni seguimientos│
                    │ +       │ │ + sus   │ │ + vínculo activo│
                    │ seguim. │ │ seguim. │ │  requerido)     │
                    └─────────┘ └─────────┘ └─────────────────┘
                           │          │          │
                    ┌──────▼──────────▼──────────▼──────────┐
                    │         AUDIT LOG generado             │
                    │  evento: HISTORIAL_CONSULTADO          │
                    │  detalle: {estudiante_id, rol_actor}   │
                    └────────────────────────────────────────┘
```

---

## 3. Los archivos creados y su rol

### 3.1 Adaptador de API — `at360/adapters/api/historial/`

Este es el punto de entrada HTTP. Contiene la lógica de presentación y RBAC.

#### `views.py` — La vista principal

```python
class HistorialEstudianteView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, estudiante_id: int):
        actor = resolve_domain_user(request.user)  # ORM → dominio puro

        if actor.rol == RolUsuario.PADRE:
            # 1. Verificar vínculo activo
            if not VinculoPadreEstudianteORM.objects.filter(
                padre_id=actor.id, estudiante_id=estudiante_id, activo=True
            ).exists():
                return Response({'detail': 'No tiene vínculo activo...'}, status=403)
            # 2. Solo alertas NO cerradas, sin descripción ni seguimientos
            ...

        elif actor.rol == RolUsuario.DOCENTE:
            # Solo alertas donde docente_id == actor.id
            alertas_qs = AlertaORM.objects.filter(
                estudiante_id=estudiante_id, docente_id=actor.id
            )
            ...

        elif actor.rol in (RolUsuario.COORDINADOR, RolUsuario.RECTOR, RolUsuario.ADMIN_TI):
            # TODAS las alertas del estudiante
            alertas_qs = AlertaORM.objects.filter(estudiante_id=estudiante_id)
            ...

        # T-14.4: Audit log en CADA acceso
        DjangoAuditoriaRepository().registrar(
            actor_correo=actor.correo,
            evento='HISTORIAL_CONSULTADO',
            detalle={'estudiante_id': estudiante_id, 'rol_actor': actor.rol},
        )
        return Response({'estudiante_id': estudiante_id, 'alertas': data})
```

**¿Por qué no hay un Use Case separado?** Esta vista combina lógica de presentación (qué campos mostrar) con lógica de acceso (RBAC). Dado que el RBAC depende directamente de los modelos ORM y la respuesta varía completamente por rol, ponerlo en la vista es el enfoque más claro y directo para este caso.

#### `serializers.py` — Dos vistas del mismo dato

```python
# Para Coordinador y Docente: todos los campos
class AlertaHistorialCompletoSerializer(serializers.ModelSerializer):
    seguimientos = serializers.SerializerMethodField()
    class Meta:
        model = AlertaORM
        fields = ['id', 'modulo', 'estado', 'nivel_riesgo',
                  'descripcion', 'docente_id', 'timestamp', 'seguimientos']

# Para Padre: solo lo que puede ver
class AlertaHistorialRestringidoSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlertaORM
        fields = ['id', 'modulo', 'estado', 'nivel_riesgo', 'timestamp']
        # ← SIN descripcion, SIN docente_id, SIN seguimientos
```

**Patrón importante:** En lugar de un solo serializer con campos condicionales, usamos **dos serializers distintos**. Esto hace que sea imposible "olvidarse" de ocultar un campo sensible — si usas el serializer restringido, simplemente no tiene ese campo.

#### `urls.py` — La URL del endpoint

```python
urlpatterns = [
    path('<int:estudiante_id>/historial/', HistorialEstudianteView.as_view(), name='historial-estudiante'),
]
```

Registrado en `config/urls.py` como:
```python
path('api/v1/estudiantes/', include('at360.adapters.api.historial.urls')),
```

Resultado: `GET /api/v1/estudiantes/77/historial/`

---

### 3.2 Función auxiliar `_build_seguimientos_map`

```python
def _build_seguimientos_map(alerta_ids: list[int]) -> dict[int, list]:
    qs = SeguimientoORM.objects.filter(alerta_id__in=alerta_ids).order_by('timestamp')
    result: dict[int, list] = {}
    for s in qs:
        result.setdefault(s.alerta_id, []).append(s)
    return result
```

**¿Por qué existe esta función?** Resolver el problema N+1 de base de datos.

**El problema N+1:** Si por cada alerta hiciéramos `SeguimientoORM.objects.filter(alerta_id=alerta.id)`, haríamos 1 query por alerta. Con 20 alertas → 20 queries. Con 100 alertas → 100 queries.

**La solución:** Una sola query que trae todos los seguimientos de todas las alertas, y luego los agrupa en un diccionario en Python. Con 100 alertas → 1 query total.

```
ANTES (N+1):           DESPUÉS (1 query):
alerta 1 → query 1     query única: WHERE alerta_id IN (1,2,3,...,100)
alerta 2 → query 2     → agrupar en Python: {1: [seg_a, seg_b], 2: [seg_c], ...}
alerta 3 → query 3     → pasar al serializer como contexto
...
alerta N → query N
```

---

## 4. Flujo completo de una petición

### Caso: Coordinador consulta historial del estudiante #77

```
HTTP GET /api/v1/estudiantes/77/historial/
  Authorization: Bearer <JWT del Coordinador>
          │
          ▼
[JWTAuthentication middleware]
  ↳ Decodifica el token → obtiene request.user (UsuarioORM)
          │
          ▼
[HistorialEstudianteView.get()]
  ↳ resolve_domain_user(request.user)
      → Usuario(id=3, rol='Coordinador', nivel_acceso=3, ...)
          │
          ▼
[Lógica RBAC]
  ↳ rol == 'Coordinador' → rama coordinador
  ↳ AlertaORM.objects.filter(estudiante_id=77).order_by('-timestamp')
      → [Alerta#12 (activa), Alerta#8 (cerrada), Alerta#3 (en_seguimiento)]
          │
          ▼
[_build_seguimientos_map([12, 8, 3])]
  ↳ SeguimientoORM.objects.filter(alerta_id__in=[12,8,3])
      → {12: [Seg#45, Seg#46], 8: [], 3: [Seg#22]}
          │
          ▼
[AlertaHistorialCompletoSerializer]
  ↳ Serializa cada alerta con sus seguimientos anidados
          │
          ▼
[DjangoAuditoriaRepository.registrar()]
  ↳ LogAuditoriaORM.objects.create(
        actor_correo='coord@ied.co',
        evento='HISTORIAL_CONSULTADO',
        detalle={'estudiante_id': 77, 'rol_actor': 'Coordinador'}
    )
          │
          ▼
HTTP 200 OK
{
  "estudiante_id": 77,
  "alertas": [
    {
      "id": 12, "modulo": "MOD-03", "estado": "activa",
      "nivel_riesgo": "critico", "descripcion": "Texto completo...",
      "docente_id": 5, "timestamp": "2026-05-20T10:30:00Z",
      "seguimientos": [
        {"id": 45, "tipo_intervencion": "reunion", "observaciones": "...", "timestamp": "..."},
        {"id": 46, "tipo_intervencion": "llamada", "observaciones": "...", "timestamp": "..."}
      ]
    },
    ...
  ]
}
```

### Caso: Padre consulta historial de su hijo #77

```
HTTP GET /api/v1/estudiantes/77/historial/
  Authorization: Bearer <JWT del Padre>
          │
          ▼
[Lógica RBAC]
  ↳ rol == 'Padre'
  ↳ VinculoPadreEstudianteORM.filter(padre_id=9, estudiante_id=77, activo=True).exists()
      → True ✓
  ↳ AlertaORM.filter(estudiante_id=77).exclude(estado='cerrada')
      → [Alerta#12 (activa), Alerta#3 (en_seguimiento)]
          │
          ▼
[AlertaHistorialRestringidoSerializer]
  ↳ Solo: id, modulo, estado, nivel_riesgo, timestamp
          │
          ▼
HTTP 200 OK
{
  "estudiante_id": 77,
  "alertas": [
    {"id": 12, "modulo": "MOD-03", "estado": "activa",
     "nivel_riesgo": "critico", "timestamp": "2026-05-20T10:30:00Z"},
    ...
  ]
  // SIN descripcion, SIN docente_id, SIN seguimientos
}
```

---

## 5. Tests de aceptación

### Archivo: `tests/hu14/test_historial_api.py`

Los tests usan la base de datos Neon real (a través del `NeonTestRunner` configurado en `config/test_runner.py`), no mocks.

#### Tests para Coordinador (`TestHU14HistorialCoordinador`)

| Test | Escenario Gherkin | Resultado esperado |
|---|---|---|
| `test_coordinador_ve_todas_las_alertas_y_seguimientos` | Coordinador consulta historial | 200 + alertas activas Y cerradas + seguimientos anidados |
| `test_coordinador_genera_registro_en_audit_log` | Cada consulta queda en audit log | `LogAuditoriaORM` con evento `HISTORIAL_CONSULTADO` |
| `test_sin_autenticacion_devuelve_401` | Sin token JWT | 401 |

#### Tests para Docente (`TestHU14HistorialDocente`)

| Test | Escenario | Resultado esperado |
|---|---|---|
| `test_docente_solo_ve_sus_propias_alertas` | Docente con 1 alerta propia + 1 de otro docente | Solo ve 1 (la suya) |
| `test_docente_ve_descripcion_y_seguimientos` | Docente consulta | Respuesta incluye `descripcion` y `seguimientos` |

#### Tests para Padre (`TestHU14HistorialPadre`)

| Test | Escenario Gherkin | Resultado esperado |
|---|---|---|
| `test_padre_no_ve_alertas_cerradas` | Padre consulta historial con 1 activa + 1 cerrada | Solo ve 1 (la activa) |
| `test_padre_no_recibe_descripcion_ni_seguimientos` | Vista restringida | No hay campos `descripcion`, `seguimientos`, `docente_id` |
| `test_padre_sin_vinculo_activo_recibe_403` | Padre sin vínculo | 403 Forbidden |
| `test_padre_con_vinculo_inactivo_recibe_403` | Vínculo revocado | 403 Forbidden |

**Total: 9 tests** — cubren los 3 escenarios Gherkin de Taiga + casos borde de seguridad.

---

## 6. Tabla resumen de archivos

| Archivo | Capa | Descripción |
|---|---|---|
| `at360/adapters/api/historial/__init__.py` | API | Módulo Python |
| `at360/adapters/api/historial/views.py` | API | Lógica RBAC + audit log |
| `at360/adapters/api/historial/serializers.py` | API | 2 serializers (completo / restringido) |
| `at360/adapters/api/historial/urls.py` | API | Ruta `<id>/historial/` |
| `config/urls.py` | Config | Registro de `api/v1/estudiantes/` |
| `tests/hu14/test_historial_api.py` | Tests | 9 tests de aceptación |

**Modelos reutilizados (sin modificar):**
- `AlertaORM` — `at360/adapters/db/alertas/models.py`
- `SeguimientoORM` — `at360/adapters/db/seguimientos/models.py`
- `VinculoPadreEstudianteORM` — `at360/adapters/db/vinculos/models.py`
- `LogAuditoriaORM` — `at360/adapters/db/usuarios/models.py`
- `DjangoAuditoriaRepository` — `at360/adapters/db/usuarios/repositories.py`

---

## 7. Criterios de aceptación verificados

| Criterio (Taiga) | Implementado | Cómo |
|---|---|---|
| Coordinador ve alertas activas + cerradas | ✅ | Sin filtro de estado |
| Coordinador ve seguimientos cronológicos | ✅ | `_build_seguimientos_map` + `order_by('timestamp')` |
| Audit log por cada acceso | ✅ | `DjangoAuditoriaRepository.registrar()` al final de cada GET |
| Padre solo ve alertas abiertas | ✅ | `.exclude(estado='cerrada')` |
| Padre NO ve descripciones ni seguimientos | ✅ | `AlertaHistorialRestringidoSerializer` sin esos campos |
| Padre sin vínculo recibe 403 | ✅ | Verificación `VinculoPadreEstudianteORM` |
| Sin autenticación recibe 401 | ✅ | `permission_classes = [IsAuthenticated]` |

**Pendiente (Andrés — frontend):**
- T-14.1: Vista historial 360 para Coordinador
- T-14.2: Conectar historial al endpoint real desde el frontend
