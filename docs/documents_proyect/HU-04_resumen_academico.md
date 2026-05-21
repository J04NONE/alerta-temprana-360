# HU-04 — Revocación del Acceso de un Padre de Familia
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.  
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

El **Coordinador** necesita poder revocar el acceso de un padre de familia cuando la situación lo requiere (retiro del estudiante, conflicto, solicitud del padre, etc.). Cuando se revoca un acceso, el sistema debe:

1. Marcar el **vínculo padre–estudiante** como inactivo (`activo=False`).
2. Desactivar la **cuenta de usuario** del padre (`is_active=False`) para que sus tokens JWT dejen de funcionar inmediatamente.
3. Registrar un **log de auditoría** inmutable con quién revocó, a quién, la razón y el timestamp.
4. Exigir una **razón mínima de 20 caracteres** para garantizar trazabilidad.
5. Responder en **menos de 5 segundos** (criterio de rendimiento del Taiga).

El resultado es un endpoint: `POST /api/v1/vinculos/revocar/<padre_id>/`

---

## 2. La gran idea: Arquitectura Hexagonal + CQRS

HU-04 introduce el **patrón Command** (parte de CQRS — Command Query Responsibility Segregation). En lugar de poner la lógica directamente en la view, la encapsulamos en un objeto inmutable:

┌─────────────────────────────────────────────────────────────────┐
│  MUNDO EXTERIOR (HTTP, Base de Datos, Tests)                    │
├─────────────────────────────────────────────────────────────────┤
│  ADAPTADORES                                                    │
│  - API: RevocarAccesoView (solo Coordinadores, nivel >= 3)      │
│  - DB: VinculoPadreEstudianteORM, UsuarioORM                    │
├─────────────────────────────────────────────────────────────────┤
│  PUERTOS                                                        │
│  - IVinculoRepository: revocar_padre / buscar_activo_por_padre  │
│  - IUsuarioRepository: desactivar                               │
├─────────────────────────────────────────────────────────────────┤
│  CAPA DE APLICACIÓN (COMMAND)                                   │
│  - RevocarAccesoCommand: datos de la operación (inmutable)      │
│  - RevocarAccesoHandler: orquesta revocación + auditoría        │
├─────────────────────────────────────────────────────────────────┤
│  DOMINIO (NÚCLEO PURO)                                          │
│  - VinculoPadreEstudiante: incluye campo activo: bool = True    │
└─────────────────────────────────────────────────────────────────┘
```

**¿Qué es CQRS en este contexto?** Separamos las operaciones en dos categorías:
- **Commands** (escritura): `RevocarAccesoCommand` — cambia el estado del sistema.
- **Queries** (lectura): listados, consultas — no cambian nada.

Un Command es un objeto frozen que dice **qué** hacer. El Handler es quien **cómo** hacerlo.

---

## 3. Los archivos creados y modificados

### 3.1 Dominio modificado — `at360/domain/vinculo.py`

```python
@dataclass(frozen=True)
class VinculoPadreEstudiante:
    id: int | None
    padre_id: int
    estudiante_id: int
    vinculado_en: datetime
    activo: bool = True        # ← NUEVO: campo agregado para HU-04
```

**¿Por qué el dominio necesita `activo`?** El repositorio retorna un `VinculoPadreEstudiante` al handler, y el handler necesita saber si ya está revocado. Poner esta lógica en el dominio (no en el ORM) mantiene el invariante de negocio en el lugar correcto.

**¿Por qué `default=True`?** Los vinculos creados en HU-02 no pasaban el campo `activo` — gracias al default, el código existente no se rompe. Es retrocompatible hacia atrás.

---

### 3.2 Puertos ampliados — `at360/ports/repositories.py`

```python
class IUsuarioRepository(ABC):
    @abstractmethod
    def guardar(self, usuario: Usuario) -> Usuario: ...
    @abstractmethod
    def existe_por_correo(self, correo: str) -> bool: ...
    @abstractmethod
    def desactivar(self, usuario_id: int) -> None: ...   # ← NUEVO

class IVinculoRepository(ABC):
    @abstractmethod
    def guardar(self, vinculo: VinculoPadreEstudiante) -> VinculoPadreEstudiante: ...
    @abstractmethod
    def revocar_padre(self, padre_id: int, razon: str) -> VinculoPadreEstudiante: ...  # ← NUEVO
    @abstractmethod
    def buscar_activo_por_padre(self, padre_id: int) -> VinculoPadreEstudiante | None: ...  # ← NUEVO
```

**Regla de diseño:** El handler solo llama métodos de los puertos. Nunca llama `UsuarioORM.objects.update(...)` directamente — eso sería romper la arquitectura hexagonal. El handler ordena al repositorio qué hacer; el repositorio sabe cómo hacerlo en PostgreSQL.

---

### 3.3 Capa de Aplicación — `at360/application/commands/revocar_acceso.py`

```python
@dataclass(frozen=True)
class RevocarAccesoCommand:
    padre_id: int
    razon: str
    coordinador_correo: str

class RevocarAccesoHandler:
    RAZON_MIN_CHARS = 20

    def handle(self, command: RevocarAccesoCommand) -> VinculoPadreEstudiante:
        # 1. Valida la razón mínima
        if len(command.razon.strip()) < self.RAZON_MIN_CHARS:
            raise RazonDemasiadoCortaError(...)

        # 2. Verifica que exista un vínculo activo
        vinculo = self._vinculo_repo.buscar_activo_por_padre(command.padre_id)
        if vinculo is None:
            raise VinculoNoEncontradoError(...)

        # 3. Revoca el vínculo (lo marca inactivo en DB)
        vinculo_revocado = self._vinculo_repo.revocar_padre(command.padre_id, command.razon)

        # 4. Desactiva la cuenta del padre (bloquea futuros logins JWT)
        self._usuario_repo.desactivar(command.padre_id)

        # 5. Registra auditoría inmutable
        self._auditoria.registrar(
            actor_correo=command.coordinador_correo,
            evento='PADRE_ACCESO_REVOCADO',
            detalle={'padre_id': command.padre_id, 'estudiante_id': vinculo.estudiante_id, 'razon': command.razon},
        )

        return vinculo_revocado
```

**¿Por qué validar la razón en el Handler y no solo en el Serializer?**  
El Serializer valida en la frontera HTTP (adaptador). El Handler valida en la capa de aplicación (dominio de negocio). Esto es **defensa en profundidad**: si alguien llama el handler desde otro lugar (un script, una tarea asíncrona, un test), la validación de negocio sigue aplicando aunque no pase por HTTP.

---

### 3.4 Adaptador de Base de Datos — `at360/adapters/db/vinculos/`

#### `models.py` — Nuevos campos en `VinculoPadreEstudianteORM`

```python
class VinculoPadreEstudianteORM(models.Model):
    padre_id          = models.IntegerField()
    estudiante_id     = models.IntegerField()
    vinculado_en      = models.DateTimeField()
    activo            = models.BooleanField(default=True)          # ← NUEVO
    revocado_en       = models.DateTimeField(null=True, blank=True) # ← NUEVO
    razon_revocacion  = models.TextField(null=True, blank=True)    # ← NUEVO
```

**¿Por qué guardar `razon_revocacion` en la tabla del vínculo y no solo en el log de auditoría?** Porque el log de auditoría es para el equipo técnico; la razón en el vínculo permite que una vista futura muestre al Coordinador directamente "este vínculo fue revocado porque: ...".

#### `repositories.py` — Implementación de los nuevos métodos

```python
def revocar_padre(self, padre_id: int, razon: str) -> VinculoPadreEstudiante:
    ahora = datetime.now(tz=timezone.utc)
    VinculoPadreEstudianteORM.objects.filter(padre_id=padre_id, activo=True).update(
        activo=False,
        revocado_en=ahora,
        razon_revocacion=razon,
    )
    orm = VinculoPadreEstudianteORM.objects.get(padre_id=padre_id, activo=False)
    return self._to_domain(orm)
```

**¿Por qué `.update()` y no `.save()`?** `.update()` ejecuta un solo `UPDATE` SQL atómico. `.save()` haría `SELECT + UPDATE` (dos operaciones), lo que podría producir condiciones de carrera si dos coordinadores intentan revocar al mismo padre simultáneamente.

---

### 3.5 Adaptador de API — `at360/adapters/api/vinculos/`

#### `serializers.py` — Nuevo serializer

```python
class RevocarAccesoSerializer(serializers.Serializer):
    razon = serializers.CharField(min_length=20, max_length=1000)

    def to_command(self, padre_id: int, coordinador_correo: str) -> RevocarAccesoCommand:
        return RevocarAccesoCommand(
            padre_id=padre_id,
            razon=self.validated_data['razon'],
            coordinador_correo=coordinador_correo,
        )
```

**Nota:** `padre_id` viene de la URL (no del body JSON) y `coordinador_correo` viene del `request.user` convertido por `resolve_domain_user`. El serializer solo valida el body — es el lugar correcto para la validación HTTP.

#### `views.py` — RBAC por nivel de acceso

```python
class RevocarAccesoView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, padre_id: int):
        coordinador = resolve_domain_user(request.user)
        if coordinador is None or coordinador.nivel_acceso < NivelAcceso.COORDINADOR:
            return Response({'detail': '...'}, status=403)
        # ...
```

**¿Por qué `nivel_acceso < NivelAcceso.COORDINADOR` y no `rol == 'Coordinador'`?**  
Porque el RBAC por nivel es más robusto: un Rector (nivel 4) y un Admin TI (nivel 5) también podrán revocar accesos sin que tengamos que listar todos los roles explícitamente. Los niveles forman una jerarquía natural.

---

## 4. El flujo completo de una petición HTTP


Coordinador: POST /api/v1/vinculos/revocar/10/  { "razon": "El padre solicitó retiro formal." }
        │
        ├─ JWT Middleware valida el token del Coordinador
        ├─ resolve_domain_user(request.user) → Usuario(nivel_acceso=NivelAcceso.COORDINADOR)
        ├─ RBAC: nivel_acceso >= 3 → puede continuar
        │
        ├─ RevocarAccesoSerializer.is_valid()
        │    └─ 'razon' tiene >= 20 chars → OK
        │    └─ 'razon' tiene < 20 chars → 400
        │
        ├─ serializer.to_command(padre_id=10, coordinador_correo='coord@ied.co')
        │    └─ RevocarAccesoCommand(padre_id=10, razon='...', coordinador_correo='...')
        │
        └─ RevocarAccesoHandler.handle(command)
             │
             ├─ IVinculoRepository.buscar_activo_por_padre(10)
             │    ├─ No existe → VinculoNoEncontradoError → 404
             │    └─ Existe → vinculo activo encontrado
             │
             ├─ IVinculoRepository.revocar_padre(10, razon)
             │    └─ UPDATE vinculos SET activo=False, revocado_en=NOW(), razon=... WHERE padre_id=10
             │
             ├─ IUsuarioRepository.desactivar(10)
             │    └─ UPDATE usuarios SET is_active=False WHERE id=10
             │    └─ (el JWT del padre sigue siendo sintácticamente válido hasta que expire,
             │         pero Django lo rechaza en el próximo request porque is_active=False)
             │
             └─ IAuditoriaRepository.registrar(evento='PADRE_ACCESO_REVOCADO', ...)
                  └─ INSERT INTO usuarios_logauditoriaorm ...

Response 200: { "padre_id": 10, "estudiante_id": 42, "activo": false, "mensaje": "Acceso revocado correctamente." }
```

---

## 5. ¿Cómo sé que todo funciona? Los Tests

### Tests de dominio (sin base de datos — repos en memoria)

```python
class VinculoRepoEnMemoria(IVinculoRepository):
    """Repositorio falso que vive en un dict de Python."""
    def revocar_padre(self, padre_id, razon):
        # devuelve un VinculoPadreEstudiante con activo=False

class TestRevocarAccesoHandler(unittest.TestCase):

    def test_revocacion_exitosa_marca_vinculo_inactivo(self):
        vinculo_repo = VinculoRepoEnMemoria([vinculo_activo(padre_id=10)])
        resultado = handler.handle(command_valido)
        self.assertFalse(resultado.activo)

    def test_revocacion_desactiva_usuario(self):
        self.assertIn(10, usuario_repo.desactivados)

    def test_razon_demasiado_corta_lanza_error(self):
        with self.assertRaises(RazonDemasiadoCortaError):
            handler.handle(command_con_razon_corta)
```

**¿Por qué usar repos en memoria para los tests de dominio?** Porque así los tests corren en milisegundos (sin conectarse a Neon) y prueban la lógica de negocio de forma aislada. Si el test falla, sabemos exactamente que es el Handler el que tiene el bug — no la DB ni la red.

### Tests de aceptación (con Neon PostgreSQL real)

| Test | Criterio Gherkin verificado |
|---|---|
| `test_coordinador_puede_revocar_acceso` | Coordinator revoca → 200, vínculo inactivo, padre desactivado |
| `test_revocacion_registra_auditoria` | Log `PADRE_ACCESO_REVOCADO` en DB |
| `test_razon_demasiado_corta_devuelve_400` | Razón < 20 chars → 400 |
| `test_docente_no_puede_revocar` | Docente (nivel 2) → 403 |
| `test_padre_inexistente_devuelve_404` | Sin vínculo activo → 404 |
| `test_sin_autenticacion_devuelve_401` | Sin JWT → 401 |

**Resultado: 11/11 PASSED** (5 dominio + 6 aceptación) en ~33 segundos.

---

## 6. La base de datos: Migración 0002

La migración `0002_vinculopadreestudianteorm_activo_and_more.py` agrega tres columnas a la tabla `vinculos_vinculopadreestudianteorm`:

```sql
ALTER TABLE vinculos_vinculopadreestudianteorm
  ADD COLUMN activo           BOOLEAN NOT NULL DEFAULT TRUE,
  ADD COLUMN revocado_en      TIMESTAMP WITH TIME ZONE,
  ADD COLUMN razon_revocacion TEXT;
```

**¿Por qué `DEFAULT TRUE` y no `NOT NULL` sin default?**  
Los registros existentes (vínculos de HU-02) necesitan un valor. `DEFAULT TRUE` los marca como activos automáticamente — no hay datos que migrar manualmente.

---

## 7. Resumen de archivos y su rol

| Archivo | Capa | Qué hace |
|---|---|---|
| `at360/domain/vinculo.py` | Dominio | Añade `activo: bool = True` a `VinculoPadreEstudiante` |
| `at360/ports/repositories.py` | Puerto | Añade `desactivar()`, `revocar_padre()`, `buscar_activo_por_padre()` |
| `at360/application/commands/revocar_acceso.py` | Aplicación | `RevocarAccesoCommand` + `RevocarAccesoHandler` (Python puro) |
| `at360/adapters/db/vinculos/models.py` | Adaptador DB | Añade `activo`, `revocado_en`, `razon_revocacion` al ORM |
| `at360/adapters/db/vinculos/repositories.py` | Adaptador DB | Implementa `revocar_padre()` y `buscar_activo_por_padre()` con `.update()` atómico |
| `at360/adapters/db/usuarios/repositories.py` | Adaptador DB | Implementa `desactivar()` con `.update(is_active=False)` |
| `at360/adapters/api/vinculos/serializers.py` | Adaptador API | Añade `RevocarAccesoSerializer` (razón min 20 chars) |
| `at360/adapters/api/vinculos/views.py` | Adaptador API | Añade `RevocarAccesoView` con RBAC por `nivel_acceso` |
| `at360/adapters/api/vinculos/urls.py` | Adaptador API | Mapea `POST /revocar/<padre_id>/` |
| `at360/adapters/db/vinculos/migrations/0002_...py` | Adaptador DB | Migración que agrega los 3 campos nuevos |
| `tests/hu04/test_domain_revocar.py` | Tests | 5 tests de dominio — repos en memoria, sin DB |
| `tests/hu04/test_revocar_api.py` | Tests | 6 tests de aceptación contra Neon PostgreSQL |

---

## 8. Decisiones de diseño importantes

### ¿Por qué el JWT del padre no se invalida inmediatamente?

JWT es stateless por diseño: una vez emitido, es válido hasta que expire. Para invalidarlo inmediatamente usamos una lista negra de tokens en PostgreSQL (tabla `token_blacklist`) — ver ADR-004. En este sprint, al poner `is_active=False` en `UsuarioORM` + consultar la tabla `token_blacklist`, Django rechaza el token en el siguiente request autenticado — el padre puede hacer como máximo una llamada más antes de ser bloqueado. Es una solución aceptable para el nivel de riesgo actual. Una mejora con Redis (lista negra en memoria) queda para iteraciones futuras si el volumen lo requiere.

### ¿Por qué el Coordinador envía el `padre_id` en la URL y no en el body?

Porque es un identificador de recurso (RESTful): el recurso es el vínculo del padre `padre_id`. El body contiene los datos de la operación (razón). Esta separación es semánticamente correcta y facilita el logging y la autorización (un middleware puede ver en la URL a qué recurso se accede sin parsear el body).

### ¿Por qué `RazonDemasiadoCortaError` en el handler si el serializer ya valida `min_length=20`?

El serializer es una validación de entrada HTTP. El error en el handler es una validación de negocio. Si alguien llama `RevocarAccesoHandler.handle()` desde un script Python directamente (sin pasar por DRF), la validación de negocio sigue aplicando. Es el principio de **defensa en profundidad**: cada capa valida lo que le corresponde.

### ¿Por qué usar `nivel_acceso >= COORDINADOR` en lugar de una lista de roles?

Si mañana se crea el rol "SubCoordinador" con nivel 3.5, automáticamente podría revocar accesos sin tocar el código. Si usáramos `rol in ['Coordinador', 'Rector', 'AdminTI']`, tendríamos que actualizar esa lista cada vez que se añade un rol con suficiente jerarquía.

---

*Documento generado al completar HU-04 del Sprint 1 — Alerta Temprana 360*  
*Fecha: 2026-05-20 | Autor: Joan Michael Murillo Saenz (SM + Backend Developer)*
