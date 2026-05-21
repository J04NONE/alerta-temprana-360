# HU-05 — Registro de Alerta en Módulo SED ⭐ Valor Nuclear
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.  
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

Esta es la historia más importante del sistema — **sin ella, AT360 no tiene razón de ser**.

Un **Docente** detecta un incidente en el aula y necesita reportarlo seleccionando el módulo SED correspondiente. El sistema debe:

1. Validar que el módulo sea uno de los 6 módulos SED reconocidos.
2. Asignar automáticamente el **nivel de riesgo** según el módulo (triage automático).
3. Crear la alerta con estado **"activa"** en la base de datos.
4. Rechazar cualquier alerta con **descripción vacía** sin crear registros parciales.
5. Restringir el acceso: solo **Docentes y Coordinadores** pueden registrar alertas.

El resultado es un endpoint: `POST /api/v1/alertas/registrar/`

---

## 2. Los 6 Módulos SED y el Triage Automático

El nivel de riesgo no lo decide el Docente — lo calcula el sistema automáticamente según el módulo elegido:

| Código | Módulo | Nivel de Riesgo |
|--------|--------|----------------|
| MOD-01 | Abuso y Violencia | **Crítico** 🔴 |
| MOD-02 | Accidentalidad Escolar | **Alto** 🟠 |
| MOD-03 | Conducta Suicida | **Crítico** 🔴 |
| MOD-04 | Consumo de SPA | **Alto** 🟠 |
| MOD-05 | Maternidad/Paternidad Tempranas | **Medio** 🟡 |
| MOD-06 | Trastornos de Aprendizaje | **Medio** 🟡 |

**¿Por qué automatizar el triage?** Porque el nivel de riesgo es una decisión institucional definida por el protocolo SED, no una opinión del Docente. Si el sistema lo dejara elegir, habría inconsistencias (un Docente podría marcar una conducta suicida como "bajo riesgo" por desconocimiento).

---

## 3. La gran idea: Arquitectura Hexagonal + Use Case

HU-05 usa el patrón **Use Case** para encapsular la lógica de negocio lejos de Django:

```
┌─────────────────────────────────────────────────────────────────┐
│  MUNDO EXTERIOR (HTTP, Base de Datos, Tests)                    │
├─────────────────────────────────────────────────────────────────┤
│  ADAPTADORES                                                    │
│  - API: AlertaCreateView (solo Docentes y Coordinadores)        │
│  - Serializer: RegistrarAlertaSerializer (valida modulo+desc)   │
│  - DB: AlertaRepositorioDB → AlertaORM                          │
├─────────────────────────────────────────────────────────────────┤
│  PUERTOS                                                        │
│  - IAlertaRepository: guardar / buscar_por_id / listar          │
├─────────────────────────────────────────────────────────────────┤
│  CAPA DE APLICACIÓN (USE CASE)                                  │
│  - AlertaDTO: datos de entrada (módulo, descripción, estudiante)│
│  - RegistrarAlertaUseCase: valida módulo, aplica triage, guarda │
├─────────────────────────────────────────────────────────────────┤
│  DOMINIO (NÚCLEO PURO)                                          │
│  - Alerta: dataclass frozen con todos los campos                │
│  - MODULOS_VALIDOS, TRIAGE_MAP: reglas de negocio               │
└─────────────────────────────────────────────────────────────────┘
```

**¿Use Case vs Command?** En HU-04 usamos `Command + Handler` (patrón CQRS). En HU-05 usamos `Use Case` — una variación más simple para operaciones que no requieren tanta separación. Ambos son correctos; la elección depende de la complejidad de la operación.

---

## 4. Los archivos creados y modificados

### 4.1 Dominio — `at360/domain/alerta.py`

```python
from dataclasses import dataclass
from datetime import datetime

MODULOS_VALIDOS = {'MOD-01', 'MOD-02', 'MOD-03', 'MOD-04', 'MOD-05', 'MOD-06'}
ESTADOS_VALIDOS = {'activa', 'en_seguimiento', 'remitida', 'cerrada'}
NIVELES_RIESGO  = {'critico', 'alto', 'medio'}

@dataclass(frozen=True)
class Alerta:
    id:            int | None
    modulo:        str
    estado:        str
    nivel_riesgo:  str
    descripcion:   str
    estudiante_id: int
    docente_id:    int
    timestamp:     datetime | None
```

**Zero-Django Policy:** `Alerta` es un dataclass puro de Python — no hereda de `models.Model` ni importa Django. Esto garantiza que la lógica de negocio sea independiente del framework y pueda probarse sin levantar ningún servidor.

La versión anterior del equipo tenía `class Alerta(models.Model)` en el dominio — esto es una violación grave porque acopla el núcleo del sistema a Django, haciendo imposible migrar de ORM o hacer tests puros.

---

### 4.2 Puerto — `at360/ports/repositories.py`

```python
class IAlertaRepository(ABC):
    @abstractmethod
    def guardar(self, alerta: Alerta) -> Alerta: ...

    @abstractmethod
    def buscar_por_id(self, alerta_id: int) -> Alerta: ...

    @abstractmethod
    def listar_por_estudiante(self, estudiante_id: int) -> list[Alerta]: ...
```

**¿Qué es un Puerto?** Es un contrato (interfaz abstracta) que define *qué* puede hacer el repositorio, sin decir *cómo*. El Use Case solo conoce el puerto — nunca el repositorio concreto. Esto permite usar un repo en memoria para tests y un repo PostgreSQL en producción, sin cambiar una línea del Use Case.

---

### 4.3 DTO — `at360/application/dtos/alerta_dto.py`

```python
@dataclass(frozen=True)
class AlertaDTO:
    modulo:        str
    descripcion:   str
    estudiante_id: int
```

**¿Qué es un DTO?** Data Transfer Object — un contenedor simple para mover datos entre capas. La vista HTTP convierte el JSON del request en un `AlertaDTO` y se lo pasa al Use Case. Así el Use Case nunca toca `request.data` ni `HttpRequest` — eso es responsabilidad del adaptador de API.

La versión anterior tenía `estudiante: object` en lugar de `estudiante_id: int`, lo que creaba dependencia en objetos ORM dentro del dominio.

---

### 4.4 Use Case — `at360/application/use_cases/registrar_alerta.py`

```python
TRIAGE_MAP = {
    'MOD-01': 'critico',  # Abuso y Violencia
    'MOD-02': 'alto',     # Accidentalidad Escolar
    'MOD-03': 'critico',  # Conducta Suicida
    'MOD-04': 'alto',     # Consumo de SPA
    'MOD-05': 'medio',    # Maternidad/Paternidad Tempranas
    'MOD-06': 'medio',    # Trastornos de Aprendizaje
}

class RegistrarAlertaUseCase:

    def ejecutar(self, dto: AlertaDTO, docente: Usuario) -> Alerta:
        # 1. Valida que el módulo sea del catálogo SED
        if dto.modulo not in MODULOS_VALIDOS:
            raise ModuloInvalidoError(f'Módulo "{dto.modulo}" no válido.')

        # 2. Triage automático (T-05.3)
        nivel_riesgo = TRIAGE_MAP[dto.modulo]

        # 3. Construye el objeto de dominio Alerta
        alerta = Alerta(
            id=None,
            modulo=dto.modulo,
            estado='activa',
            nivel_riesgo=nivel_riesgo,
            descripcion=dto.descripcion,
            estudiante_id=dto.estudiante_id,
            docente_id=docente.id,
            timestamp=None,          # la DB lo pone con auto_now_add
        )

        # 4. Persiste y retorna la alerta con id y timestamp asignados
        return self._repo.guardar(alerta)
```

**¿Por qué `id=None` y `timestamp=None` al construir?** Porque en este punto la alerta aún no existe en la base de datos — es solo un objeto de intención. El repositorio es quien asigna el `id` (autoincremental de PostgreSQL) y el `timestamp` (columna `auto_now_add`). El dominio no debe asumir cómo la DB genera estos valores.

---

### 4.5 Adaptador de Base de Datos — `at360/adapters/db/alertas/`

#### `models.py` — ORM para alertas

```python
class AlertaORM(models.Model):
    modulo        = models.CharField(max_length=6, choices=MODULO_CHOICES)
    estado        = models.CharField(max_length=20, default='activa')
    nivel_riesgo  = models.CharField(max_length=10)
    descripcion   = models.TextField(max_length=2000)
    estudiante_id = models.IntegerField()   # sin FK hasta HU-12
    docente_id    = models.IntegerField()   # sin FK hasta HU-12
    timestamp     = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'alertas'
        ordering = ['-timestamp']
```

**¿Por qué `IntegerField` y no `ForeignKey` para `estudiante_id` y `docente_id`?** Porque hasta HU-12 (Carga Masiva de Datos) no tenemos la tabla de estudiantes. Si pusiéramos ForeignKey ahora, la migración fallaría. Usamos el patrón "sin FK hasta HU-12" de forma consistente en todo el proyecto.

#### `alerta_db.py` — Repositorio concreto

```python
class AlertaRepositorioDB(IAlertaRepository):

    def guardar(self, alerta: Alerta) -> Alerta:
        orm = AlertaORM(
            modulo=alerta.modulo,
            estado=alerta.estado,
            nivel_riesgo=alerta.nivel_riesgo,
            descripcion=alerta.descripcion,
            estudiante_id=alerta.estudiante_id,
            docente_id=alerta.docente_id,
        )
        orm.save()
        return self._to_domain(orm)   # convierte de ORM a dataclass
```

**El método `_to_domain`** convierte de `AlertaORM` (objeto Django) a `Alerta` (dataclass puro). Esta conversión es fundamental — sin ella, el Use Case recibiría un objeto Django y violaría la Zero-Django Policy.

---

### 4.6 Adaptador de API — `at360/adapters/api/alertas/`

#### `serializers.py` — Validación en la frontera HTTP

```python
class RegistrarAlertaSerializer(serializers.Serializer):
    modulo        = serializers.ChoiceField(choices=MODULOS_VALIDOS)
    descripcion   = serializers.CharField(min_length=1, max_length=2000)
    estudiante_id = serializers.IntegerField(min_value=1)

    def to_dto(self) -> AlertaDTO:
        return AlertaDTO(
            modulo=self.validated_data['modulo'],
            descripcion=self.validated_data['descripcion'],
            estudiante_id=self.validated_data['estudiante_id'],
        )
```

**¿Por qué usar `ChoiceField` para el módulo?** Porque DRF genera automáticamente un mensaje de error claro: `"\"MOD-99\" is not a valid choice."`. Si dejáramos la validación solo al Use Case, el error sería genérico. El serializer valida formato; el Use Case valida lógica de negocio.

#### `views.py` — Vista con autenticación y RBAC

```python
class AlertaCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        docente = resolve_domain_user(request.user)
        if docente is None or docente.rol not in (RolUsuario.DOCENTE, RolUsuario.COORDINADOR):
            return Response({'detail': '...'}, status=403)

        serializer = RegistrarAlertaSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        dto = serializer.to_dto()
        alerta = RegistrarAlertaUseCase(repo=AlertaRepositorioDB()).ejecutar(dto, docente=docente)

        return Response({'id': alerta.id, 'modulo': alerta.modulo, ...}, status=201)
```

---

## 5. El flujo completo de una petición HTTP

```
Docente: POST /api/v1/alertas/registrar/
         { "modulo": "MOD-01", "descripcion": "Señales de abuso físico.", "estudiante_id": 42 }
        │
        ├─ JWT Middleware valida el token
        ├─ resolve_domain_user(request.user) → Usuario(rol='Docente', nivel_acceso=2)
        ├─ RBAC: rol in (DOCENTE, COORDINADOR) → puede continuar
        │
        ├─ RegistrarAlertaSerializer.is_valid()
        │    ├─ modulo='MOD-01' → ChoiceField OK
        │    ├─ descripcion='...' → min_length=1 OK
        │    └─ estudiante_id=42 → IntegerField OK
        │
        ├─ serializer.to_dto() → AlertaDTO(modulo='MOD-01', descripcion='...', estudiante_id=42)
        │
        └─ RegistrarAlertaUseCase.ejecutar(dto, docente=docente)
             │
             ├─ 'MOD-01' in MODULOS_VALIDOS → OK
             ├─ TRIAGE_MAP['MOD-01'] → 'critico'
             ├─ Alerta(id=None, modulo='MOD-01', estado='activa', nivel_riesgo='critico', ...)
             │
             └─ IAlertaRepository.guardar(alerta)
                  └─ AlertaORM(...).save()
                  └─ _to_domain(orm) → Alerta(id=1, timestamp=2026-05-20T..., ...)

Response 201: { "id": 1, "modulo": "MOD-01", "nivel_riesgo": "critico", "estado": "activa", "timestamp": "..." }
```

---

## 6. ¿Cómo sé que todo funciona? Los Tests

### Tests de dominio — `tests/hu05/test_domain_alerta.py`

```
8 tests sin base de datos (corren en < 1 segundo)
```

| Test | Qué verifica |
|---|---|
| `test_mod01_abuso_violencia_es_critico` | Triage MOD-01 → 'critico' |
| `test_mod03_conducta_suicida_es_critico` | Triage MOD-03 → 'critico' |
| `test_mod02_accidentalidad_es_alto` | Triage MOD-02 → 'alto' |
| `test_mod04_consumo_spa_es_alto` | Triage MOD-04 → 'alto' |
| `test_mod05_maternidad_es_medio` | Triage MOD-05 → 'medio' |
| `test_mod06_trastornos_aprendizaje_es_medio` | Triage MOD-06 → 'medio' |
| `test_estado_inicial_es_activa` | `alerta.estado == 'activa'` siempre |
| `test_modulo_invalido_lanza_error` | MOD-99 → `ModuloInvalidoError` |

**Patrón: repo en memoria**

```python
class AlertaRepoEnMemoria(IAlertaRepository):
    """Simula la DB con una lista de Python."""
    def guardar(self, alerta):
        guardada = Alerta(id=self._next_id, ...)
        self._alertas.append(guardada)
        return guardada
```

### Tests de aceptación — `tests/hu05/test_alerta_api.py`

```
7 tests (6 activos + 1 bloqueado pendiente HU-12)
```

| Test | Criterio Gherkin | Resultado esperado |
|---|---|---|
| `test_docente_registra_alerta_exitosa` | Docente autenticado + datos válidos | 201, estado='activa' |
| `test_alerta_critica_mod03_tiene_nivel_critico` | MOD-03 → nivel_riesgo | 201, 'critico' |
| `test_alerta_mod05_tiene_nivel_medio` | MOD-05 → nivel_riesgo | 201, 'medio' |
| `test_descripcion_vacia_devuelve_400_sin_registro_parcial` | Descripción vacía | 400, sin INSERT en DB |
| `test_modulo_invalido_devuelve_400` | Módulo fuera de catálogo | 400 |
| `test_sin_autenticacion_devuelve_401` | Sin JWT | 401 |
| `test_padre_no_puede_registrar_alerta` | Rol incorrecto | 403 |
| `test_rls_estudiante_ajeno_pendiente_hu12` | Estudiante ajeno → 403 | **@skip** (bloqueado HU-12) |

**¿Por qué el test de RLS está bloqueado?** Porque verificar que un estudiante "pertenece" a un docente requiere la tabla de asignaciones docente-estudiante, que se construye en **HU-12 — Carga Masiva de Datos Académicos (CSV)**. Este escenario del Gherkin de Taiga no se puede implementar hasta que HU-12 esté completado. Lo marcamos con `@unittest.skip` para que quede documentado y no se pierda en el backlog.

---

## 7. ¿Qué quedó pendiente?

| Pendiente | Razón | Bloqueado por |
|---|---|---|
| Notificación email al Coordinador | Pendiente — requiere servicio SMTP externo | HU-05 T-05.4 / DT-01 (ver ADR-001: Sin Celery) |
| Dashboard del Coordinador con indicador CRÍTICO | Frontend — vista de alertas | HU-05 T-05.5 (Andrés) |
| RLS: verificar que estudiante pertenece al docente | Requiere tabla de asignaciones | HU-12 |

La arquitectura ya está preparada para estos cambios: `RegistrarAlertaUseCase.ejecutar()` puede llamar a `notificar_coordinador(alerta.id)` cuando el servicio de notificaciones esté configurado, sin cambiar la interfaz pública del use case. La implementación asíncrona real (colas de tareas) podría usar Celery en el futuro si el volumen lo justifica (ver ADR-001).

---

## 8. Resumen de archivos y su rol

| Archivo | Capa | Qué hace |
|---|---|---|
| `at360/domain/alerta.py` | Dominio | `Alerta` dataclass puro + `MODULOS_VALIDOS` + `NIVELES_RIESGO` |
| `at360/application/dtos/alerta_dto.py` | Aplicación | `AlertaDTO(modulo, descripcion, estudiante_id)` — datos de entrada |
| `at360/application/use_cases/registrar_alerta.py` | Aplicación | `RegistrarAlertaUseCase` + triage automático + `ModuloInvalidoError` |
| `at360/ports/repositories.py` | Puerto | `IAlertaRepository` con `guardar / buscar_por_id / listar_por_estudiante` |
| `at360/adapters/db/alertas/models.py` | Adaptador DB | `AlertaORM` — tabla `alertas_alertaorm` en PostgreSQL |
| `at360/adapters/db/alertas/alerta_db.py` | Adaptador DB | `AlertaRepositorioDB` — implementa `IAlertaRepository` con ORM |
| `at360/adapters/db/alertas/migrations/0001_initial.py` | Adaptador DB | Crea la tabla `alertas_alertaorm` en Neon |
| `at360/adapters/api/alertas/serializers.py` | Adaptador API | `RegistrarAlertaSerializer` — valida modulo (ChoiceField) + descripcion |
| `at360/adapters/api/alertas/alerta_api.py` | Adaptador API | `AlertaCreateView` — RBAC Docente/Coordinador, orquesta serializer → use case |
| `at360/adapters/api/alertas/urls.py` | Adaptador API | Mapea `POST /registrar/` a `AlertaCreateView` |
| `tests/hu05/test_domain_alerta.py` | Tests | 8 tests de triage y validaciones — sin DB |
| `tests/hu05/test_alerta_api.py` | Tests | 7 tests de aceptación (6 activos + 1 @skip) |

---

## 9. Decisiones de diseño importantes

### ¿Por qué el triage está en el Use Case y no en el modelo Alerta?

El triage es una **política de negocio**, no una propiedad intrínseca de la alerta. Podría cambiar: "el año que viene MOD-02 pasa a Crítico". Si el triage estuviera en el constructor de `Alerta`, cambiar la política requeriría modificar el dominio. Al tenerlo en `TRIAGE_MAP` dentro del Use Case, solo cambiamos ese diccionario.

### ¿Por qué usar `ChoiceField` en el serializer Y `MODULOS_VALIDOS` en el Use Case?

**Dos capas, dos responsabilidades:**
- El serializer (adaptador HTTP) valida que el valor sea un string del catálogo → error de formato.
- El Use Case (aplicación) valida que el módulo sea válido para la lógica de negocio → error semántico.

Si alguien llama el Use Case sin pasar por DRF (desde un script, un management command como `check_escalamientos`, un test directo), la validación de negocio sigue aplicando. El serializer solo protege la frontera HTTP.

### ¿Por qué `application/signals.py` está vacío?

La versión original tenía:
```python
@receiver(post_save, sender=Alerta)
def alerta_creada(sender, instance, created, **kwargs):
    notificar_coordinador.delay(instance.id)
```

Esto viola la Zero-Django Policy (usa `post_save` de Django en la capa de aplicación) y además referenciaba `Alerta` como modelo Django. Lo reemplazamos por una llamada directa desde `RegistrarAlertaUseCase` (actualmente un stub con `logger.warning`). Los signals de Django no deben cruzar la frontera hacia la capa de aplicación.

---

*Documento generado al completar HU-05 del Sprint 1 — Alerta Temprana 360*  
*Fecha: 2026-05-20 | Autor: Joan Michael Murillo Saenz (SM + Backend Developer)*
