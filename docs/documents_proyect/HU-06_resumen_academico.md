# HU-06 — Completar Checklist SED antes de Guardar Alerta
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.  
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

**HU-06 extiende HU-05** — no crea un endpoint nuevo, sino que enriquece el registro de alerta con un formulario estructurado obligatorio llamado **Checklist SED** (RF-10).

El problema: cuando un Docente registraba una alerta con solo `módulo` y `descripción libre`, el reporte podía carecer de información crítica exigida por entes externos (Inspección de Educación, ICBF). Un informe sin hora exacta del incidente o sin el estado del NNA en el momento es devuelto y obliga al Docente a reconstruirlo de memoria días después.

La solución: antes de guardar cualquier alerta, el sistema **obliga** a completar cuatro campos del protocolo SED:

| Campo | Tipo | Regla |
|---|---|---|
| `fecha_incidente` | `datetime` | **Obligatorio** — cuándo ocurrió |
| `estado_nna` | `enum` | **Obligatorio** — `estable`, `alterado`, `riesgo_inminente` |
| `testigos_evidencias` | `texto libre` | Opcional — quiénes presenciaron, qué evidencias hay |
| `registro_acciones` | `texto libre` | Opcional — qué entidad fue notificada y cuándo |

---

## 2. ¿Qué es el NNA y por qué importa su estado?

**NNA = Niño, Niña, Adolescente.** Es la terminología oficial del protocolo SED y del Código de Infancia y Adolescencia (Ley 1098 de 2006).

El `estado_nna` al momento del incidente es un indicador de urgencia:
- **`estable`** → el NNA está tranquilo, no requiere intervención inmediata de salud
- **`alterado`** → el NNA muestra angustia, llanto, agitación
- **`riesgo_inminente`** → peligro inmediato para la integridad del NNA → activa protocolos de emergencia

Este campo no puede ser texto libre porque el protocolo SED requiere vocabulario controlado para comparación estadística entre IEDs.

---

## 3. La gran idea: Validación en dos capas (defensa en profundidad)

HU-06 introduce un patrón importante: **validar el mismo invariante en dos puntos distintos de la arquitectura**.

```
┌─────────────────────────────────────────────────────────────────────┐
│  HTTP REQUEST                                                        │
│  POST /api/v1/alertas/registrar/                                     │
│  { "modulo": "MOD-01", "fecha_incidente": null, ... }               │
├─────────────────────────────────────────────────────────────────────┤
│  CAPA 1 — SERIALIZER (frontera HTTP)                                 │
│  RegistrarAlertaSerializer                                           │
│  fecha_incidente = DateTimeField()          → requerido, format ISO  │
│  estado_nna      = ChoiceField(choices=...) → requerido, valor fijo  │
│  ❌ Si falta → HTTP 400 (error de formato, no llega al use case)     │
├─────────────────────────────────────────────────────────────────────┤
│  CAPA 2 — USE CASE (lógica de negocio)                               │
│  RegistrarAlertaUseCase                                              │
│  if dto.fecha_incidente is None → ChecklistSEDIncompletoError        │
│  if dto.estado_nna not in ESTADOS_NNA_VALIDOS → mismo error          │
│  ❌ Si falta → HTTP 400 (error de negocio, capturado en la vista)    │
├─────────────────────────────────────────────────────────────────────┤
│  DB (Neon PostgreSQL)                                                │
│  fecha_incidente = DateTimeField(null=True) — columna retrocompatible│
│  estado_nna      = CharField(null=True, choices=...)                 │
└─────────────────────────────────────────────────────────────────────┘
```

**¿Por qué validar dos veces?**

La capa 1 (serializer) protege la frontera HTTP — es rápida y da mensajes de error DRF estándar. La capa 2 (use case) protege la lógica de negocio — garantiza que *ningún cliente* pueda registrar una alerta incompleta, incluso si alguien llama al Use Case directamente desde un script, un management command o un test de integración que no pase por DRF. Es el mismo principio que usar `NOT NULL` en la DB además de validar en la aplicación.

---

## 4. Los archivos modificados y creados

### 4.1 Dominio — `at360/domain/alerta.py` (modificado)

Se agregaron 4 nuevos campos al dataclass `Alerta`. **Todos son opcionales a nivel de tipo** (`| None = None`) para mantener retrocompatibilidad con alertas antiguas que no tenían checklist. La obligatoriedad se aplica en el Use Case, no en el constructor del dominio.

```python
@dataclass(frozen=True)
class Alerta:
    # --- campos HU-05 (originales) ---
    id:            int | None
    modulo:        str
    estado:        str
    nivel_riesgo:  str
    descripcion:   str
    estudiante_id: int
    docente_id:    int
    # --- campos HU-06 (Checklist SED) ---
    fecha_incidente:     datetime | None = None   # cuándo ocurrió
    estado_nna:          str | None = None        # estable / alterado / riesgo_inminente
    testigos_evidencias: str | None = None        # opcional
    registro_acciones:   str | None = None        # opcional
    timestamp:           datetime | None = None
```

**Decisión de diseño:** los campos son `Optional` en el dominio pero requeridos en la capa de aplicación. Esto permite que la misma clase `Alerta` represente tanto registros pre-HU-06 (sin checklist) como post-HU-06 (con checklist), sin migrar ni invalidar datos históricos.

---

### 4.2 Use Case — `at360/application/use_cases/registrar_alerta.py` (modificado)

Se agregó `ESTADOS_NNA_VALIDOS` y la validación del checklist antes de construir el objeto `Alerta`:

```python
ESTADOS_NNA_VALIDOS = {'estable', 'alterado', 'riesgo_inminente'}

class ChecklistSEDIncompletoError(Exception):
    pass

class RegistrarAlertaUseCase:
    def ejecutar(self, dto: AlertaDTO, docente: Usuario) -> Alerta:
        # Validación preexistente (HU-05)
        if dto.modulo not in MODULOS_VALIDOS:
            raise ModuloInvalidoError(...)

        # Validación HU-06: Checklist SED obligatorio
        if dto.fecha_incidente is None:
            raise ChecklistSEDIncompletoError(
                'El campo "Fecha y hora del incidente" es obligatorio.'
            )
        if dto.estado_nna is None:
            raise ChecklistSEDIncompletoError(
                'El campo "Estado del NNA al momento" es obligatorio.'
            )
        if dto.estado_nna not in ESTADOS_NNA_VALIDOS:
            raise ChecklistSEDIncompletoError(
                f'Valor de estado_nna no válido: "{dto.estado_nna}". '
                'Use: estable, alterado, riesgo_inminente.'
            )

        nivel_riesgo = TRIAGE_MAP[dto.modulo]
        alerta = Alerta(
            id=None, modulo=dto.modulo, estado='activa',
            nivel_riesgo=nivel_riesgo, descripcion=dto.descripcion,
            estudiante_id=dto.estudiante_id, docente_id=docente.id,
            fecha_incidente=dto.fecha_incidente,
            estado_nna=dto.estado_nna,
            testigos_evidencias=dto.testigos_evidencias,
            registro_acciones=dto.registro_acciones,
            timestamp=None,
        )
        return self._repo.guardar(alerta)
```

**Zero-Django Policy:** el Use Case no importa nada de `django.*` ni `rest_framework.*`.

---

### 4.3 DTO — `at360/application/dtos/alerta_dto.py` (modificado)

Los 4 campos del checklist se agregaron como opcionales al DTO:

```python
@dataclass(frozen=True)
class AlertaDTO:
    modulo:              str
    descripcion:         str
    estudiante_id:       int
    fecha_incidente:     datetime | None = None
    estado_nna:          str | None = None
    testigos_evidencias: str | None = None
    registro_acciones:   str | None = None
```

---

### 4.4 Serializer — `at360/adapters/api/alertas/serializers.py` (modificado)

Se agregaron los 4 campos al serializer. Los obligatorios (`fecha_incidente`, `estado_nna`) no tienen `required=False`. Los opcionales sí.

```python
from at360.application.use_cases.registrar_alerta import ESTADOS_NNA_VALIDOS  # fuente única de verdad

class RegistrarAlertaSerializer(serializers.Serializer):
    modulo              = serializers.ChoiceField(choices=sorted(MODULOS_VALIDOS))
    descripcion         = serializers.CharField(min_length=1, max_length=2000)
    estudiante_id       = serializers.IntegerField(min_value=1)
    fecha_incidente     = serializers.DateTimeField()
    estado_nna          = serializers.ChoiceField(choices=sorted(ESTADOS_NNA_VALIDOS))
    testigos_evidencias = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    registro_acciones   = serializers.CharField(required=False, allow_blank=True, max_length=2000)

    def to_dto(self) -> AlertaDTO:
        return AlertaDTO(
            ...
            testigos_evidencias=self.validated_data.get('testigos_evidencias') or None,
            registro_acciones=self.validated_data.get('registro_acciones') or None,
        )
```

**Decisión clave:** `ESTADOS_NNA_VALIDOS` se importa desde el Use Case — no se define en el serializer. Si en el futuro se agrega un nuevo estado (ej. `'derivado_salud'`), se cambia en un solo lugar y el serializer lo refleja automáticamente. Esto evita bugs por divergencia entre capas.

**Normalización `"" → None`:** el `or None` convierte strings vacíos a `None` para los campos opcionales, manteniendo consistencia con el `null=True` de la base de datos.

---

### 4.5 Vista — `at360/adapters/api/alertas/alerta_api.py` (modificado)

La respuesta 201 ahora incluye todos los campos del checklist para que el cliente pueda confirmar qué se guardó:

```python
return Response(
    {
        'id': alerta.id,
        'modulo': alerta.modulo,
        'nivel_riesgo': alerta.nivel_riesgo,
        'estado': alerta.estado,
        'fecha_incidente': alerta.fecha_incidente,
        'estado_nna': alerta.estado_nna,
        'testigos_evidencias': alerta.testigos_evidencias,
        'registro_acciones': alerta.registro_acciones,
        'timestamp': alerta.timestamp,
    },
    status=status.HTTP_201_CREATED,
)
```

---

### 4.6 Modelo ORM — `at360/adapters/db/alertas/models.py` (modificado)

```python
fecha_incidente     = models.DateTimeField(null=True, blank=True)
estado_nna          = models.CharField(max_length=20, choices=ESTADO_NNA_CHOICES, null=True, blank=True)
testigos_evidencias = models.TextField(max_length=2000, null=True, blank=True)
registro_acciones   = models.TextField(max_length=2000, null=True, blank=True)
```

**¿Por qué `null=True` si son obligatorios?** Porque en la base de datos ya existen alertas de HU-05 sin estos campos. Si la columna fuera `NOT NULL`, la migración `ALTER TABLE ... ADD COLUMN` fallaría (PostgreSQL no puede agregar una columna `NOT NULL` sin valor por defecto a una tabla con filas). Al crearla nullable, la migración es segura. La obligatoriedad la garantiza la aplicación.

---

### 4.7 Migración — `0002_alertaorm_fecha_incidente_estado_nna.py` (nuevo)

```python
class Migration(migrations.Migration):
    dependencies = [('alertas', '0001_initial')]
    operations = [
        migrations.AddField('alertaorm', 'fecha_incidente',
            models.DateTimeField(blank=True, null=True)),
        migrations.AddField('alertaorm', 'estado_nna',
            models.CharField(blank=True, choices=[...], max_length=20, null=True)),
        migrations.AddField('alertaorm', 'testigos_evidencias',
            models.TextField(blank=True, max_length=2000, null=True)),
        migrations.AddField('alertaorm', 'registro_acciones',
            models.TextField(blank=True, max_length=2000, null=True)),
    ]
```

Esta migración se aplica sin downtime: `ADD COLUMN` en PostgreSQL con `null=True` es una operación `O(1)` que no bloquea lecturas ni escrituras.

---

## 5. El flujo completo de una petición HTTP

```
Docente: POST /api/v1/alertas/registrar/
{
  "modulo": "MOD-01",
  "descripcion": "El estudiante presentó marcas visibles en el brazo.",
  "estudiante_id": 42,
  "fecha_incidente": "2026-05-21T09:15:00Z",
  "estado_nna": "alterado",
  "testigos_evidencias": "Compañera de clase presente en el momento.",
  "registro_acciones": null
}
       │
       ├─ JWT Middleware: token válido → usuario autenticado
       ├─ resolve_domain_user → Usuario(id=1, rol=DOCENTE)
       ├─ RBAC: DOCENTE ✅ puede continuar
       │
       ├─ RegistrarAlertaSerializer.is_valid()
       │    ├─ modulo='MOD-01' → ChoiceField ✅
       │    ├─ fecha_incidente='2026-05-21T09:15:00Z' → DateTimeField ✅
       │    ├─ estado_nna='alterado' → ChoiceField ✅ (en ESTADOS_NNA_VALIDOS)
       │    └─ testigos_evidencias='Compañera...' → CharField ✅ (opcional presente)
       │
       ├─ serializer.to_dto()
       │    → AlertaDTO(modulo='MOD-01', fecha_incidente=datetime(2026,5,21,9,15,utc),
       │                estado_nna='alterado', testigos_evidencias='Compañera...',
       │                registro_acciones=None)
       │
       └─ RegistrarAlertaUseCase.ejecutar(dto, docente)
            ├─ 'MOD-01' in MODULOS_VALIDOS → ✅
            ├─ fecha_incidente is not None → ✅
            ├─ estado_nna='alterado' in {'estable','alterado','riesgo_inminente'} → ✅
            ├─ TRIAGE_MAP['MOD-01'] → 'critico'
            ├─ Alerta(id=None, modulo='MOD-01', estado='activa', nivel_riesgo='critico',
            │         fecha_incidente=datetime(2026,5,21,9,15,utc), estado_nna='alterado',
            │         testigos_evidencias='Compañera...', registro_acciones=None)
            └─ AlertaRepositorioDB.guardar(alerta)
                 └─ AlertaORM.save() → INSERT en Neon
                 └─ _to_domain(orm) → Alerta(id=7, timestamp=2026-05-21T09:15:01Z, ...)

Response 201:
{
  "id": 7,
  "modulo": "MOD-01",
  "nivel_riesgo": "critico",
  "estado": "activa",
  "fecha_incidente": "2026-05-21T09:15:00Z",
  "estado_nna": "alterado",
  "testigos_evidencias": "Compañera de clase presente en el momento.",
  "registro_acciones": null,
  "timestamp": "2026-05-21T14:15:01.234567Z"
}
```

---

## 6. ¿Cómo sé que todo funciona? Los Tests

### Tests de dominio — `tests/hu06/test_checklist_sed.py` (clase `TestChecklistSEDCamposObligatorios`)

```
6 tests sin base de datos — puro Python, sin Django
```

| Test | Qué verifica |
|---|---|
| `test_fecha_incidente_faltante_lanza_error` | `fecha_incidente=None` → `ChecklistSEDIncompletoError` con "fecha" en mensaje |
| `test_estado_nna_faltante_lanza_error` | `estado_nna=None` → error con "estado del nna" en mensaje |
| `test_estado_nna_invalido_lanza_error` | `estado_nna='invalido'` → `ChecklistSEDIncompletoError` |
| `test_ambos_campos_obligatorios_presentes_exito` | checklist completo → alerta creada sin errores |
| `test_campos_opcionales_se_persisten` | `testigos_evidencias` y `registro_acciones` → llegan al dominio |
| `test_tres_estados_nna_validos_son_aceptados` | `estable`, `alterado`, `riesgo_inminente` → todos aceptados |

### Tests de API — `tests/hu06/test_checklist_sed.py` (clase `TestChecklistSEDAPI`)

```
9 tests con base de datos (TestCase de Django)
```

| Test | Criterio Gherkin | HTTP esperado |
|---|---|---|
| `test_checklist_completo_201` | Checklist completo → alerta + campos en respuesta | 201, `fecha_incidente`, `estado_nna`, `testigos_evidencias=null`, `registro_acciones=null` |
| `test_fecha_incidente_faltante_400` | Sin `fecha_incidente` | 400 |
| `test_estado_nna_faltante_400` | Sin `estado_nna` | 400 |
| `test_estado_nna_invalido_400` | `estado_nna='invalido'` | 400 |
| `test_testigos_evidencias_opcional` | Sin `testigos_evidencias` | 201 |
| `test_registro_acciones_opcional` | Sin `registro_acciones` | 201 |
| `test_campos_opcionales_en_respuesta_cuando_se_envian` | Campos opcionales enviados → aparecen en 201 | 201, valores exactos |
| `test_fecha_incidente_en_respuesta_coincide_con_enviada` | Fecha retornada ↔ fecha enviada | 201, `'2025-06-01'` en respuesta |

---

## 7. Decisiones de diseño importantes

### ¿Por qué la obligatoriedad está en el Use Case y no en el modelo Django?

Django permite `blank=False` en un campo CharField para obligar su llenado en formularios, y `null=False` para prohibir NULL en la base de datos. Podríamos haber puesto `null=False` en `fecha_incidente`. **No lo hicimos por dos razones:**

1. **Retrocompatibilidad**: alertas existentes de HU-05 quedarían con `NULL` en esa columna. Si el campo fuera `NOT NULL`, la migración exigiría un valor por defecto, distorsionando datos históricos.
2. **Zero-Django Policy**: la regla de negocio "el checklist es obligatorio" es una política de dominio — no debería vivir en la capa de persistencia. Si mañana se cambia la DB a MongoDB, la política sigue vigente en el Use Case sin tener que buscarla en `models.py`.

### ¿Por qué `ESTADOS_NNA_VALIDOS` está en el Use Case y se importa al Serializer?

El conjunto de estados válidos es una **constante de dominio de negocio**, no una constante de API. El serializer la importa para generar la validación DRF automáticamente (`ChoiceField`), pero el Use Case es el **dueño** de esa verdad. Si en el futuro se agrega `'derivado_salud'`, se cambia en un solo lugar y ambas capas lo reflejan.

Antes de esta corrección, el serializer tenía su propia copia de `ESTADOS_NNA_VALIDOS` — esto se detectó y corrigió durante la auditoría de código para eliminar el riesgo de divergencia.

### ¿Por qué normalizar `"" → None` para campos opcionales?

El serializer tiene `allow_blank=True` para `testigos_evidencias` y `registro_acciones`. Sin la normalización, un cliente que envíe `""` guardaría un string vacío en la DB en vez de `NULL`. La DB tiene `null=True` para representar "no proporcionado". Un string vacío (`""`) y `NULL` son semánticamente distintos pero en este caso significan lo mismo ("no hay información"). Normalizamos con `or None` para mantener coherencia en la base de datos.

---

## 8. Decisión de arquitectura: checklist_sed JSONField — descartado

Durante la implementación del Sprint 2 se evaluó agregar un campo `checklist_sed = JSONField` a `AlertaORM` para almacenar los tres campos obligatorios (descripcion, fecha_incidente, estado_nna) en un JSON estructurado con fines de auditoría y despacho SED.

**Conclusión del equipo:** El campo fue descartado porque:

1. Los campos ya existen como columnas independientes en `AlertaORM` — duplicar la información en JSON es redundante.
2. El protocolo SED no exige un JSON estructurado, sino que los campos estén presentes en el registro.
3. La auditoría ya se cubre con `LogAuditoriaORM`.

El campo `checklist_sed` **no está** en el código final. La validación obligatoria se mantiene en las dos capas (serializer + use case).

---

## 9. ¿Qué quedó pendiente?

| Pendiente | Razón | Bloqueado por |
|---|---|---|
| Botón "Guardar" deshabilitado hasta completar checklist | Requiere frontend (formulario web) | T-06.3 Andrés |
| Historial de cambios del checklist (auditoría) | Requiere tabla de auditoría separada | Decisión de arquitectura pendiente |
| Validación de `fecha_incidente` no futura | Decisión del negocio: ¿puede registrarse un incidente de ayer? | Requiere criterio del cliente |

---

## 9. Resumen de archivos y su rol

| Archivo | Capa | Qué cambió en HU-06 |
|---|---|---|
| `at360/domain/alerta.py` | Dominio | +4 campos nuevos (`fecha_incidente`, `estado_nna`, `testigos_evidencias`, `registro_acciones`) |
| `at360/application/dtos/alerta_dto.py` | Aplicación | +4 campos opcionales al DTO |
| `at360/application/use_cases/registrar_alerta.py` | Aplicación | `ChecklistSEDIncompletoError` + `ESTADOS_NNA_VALIDOS` + validación checklist |
| `at360/ports/repositories.py` | Puerto | Sin cambios — `guardar(Alerta)` absorbe los nuevos campos |
| `at360/adapters/db/alertas/models.py` | Adaptador DB | +4 columnas nullable |
| `at360/adapters/db/alertas/alerta_db.py` | Adaptador DB | `guardar()` y `_to_domain()` mapean los 4 campos nuevos |
| `at360/adapters/db/alertas/migrations/0002_...py` | Adaptador DB | `ADD COLUMN` x4 — sin downtime |
| `at360/adapters/api/alertas/serializers.py` | Adaptador API | +4 campos; `ESTADOS_NNA_VALIDOS` importado desde use case |
| `at360/adapters/api/alertas/alerta_api.py` | Adaptador API | Respuesta 201 incluye todos los campos del checklist |
| `tests/hu06/test_checklist_sed.py` | Tests | 9 tests dominio + API |

---

*Documento generado al completar HU-06 del Sprint 2 — Alerta Temprana 360*  
*Fecha: 2026-05-21 | Autor: Joan Michael Murillo Saenz (SM + Backend Developer)*
