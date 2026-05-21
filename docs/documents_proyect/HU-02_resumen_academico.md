# HU-02 — Vinculación de Padre mediante OTP
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.  
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

Un **padre o madre de familia** necesita vincularse al perfil de su hijo para acceder a reportes académicos. El proceso tiene dos partes:

1. El **Administrador de TI** genera un token OTP (One-Time Password) para un estudiante específico y lo entrega al padre de forma presencial o por correo institucional.
2. El **Padre** usa ese token para registrarse en el sistema y quedar vinculado a su hijo.

Las restricciones legales de la **Ley 1581 (Habeas Data)** exigen que:
- El token raw **jamás se almacene** en la base de datos — solo su hash SHA-256.
- El token sea de uso único y tenga vigencia de 72 horas.
- Quede un registro de auditoría con el evento `PADRE_VINCULADO`.

El resultado son dos endpoints:
- `POST /api/v1/vinculos/generar-otp/` — genera el OTP (solo Admin TI).
- `POST /api/v1/vinculos/registro-padre/` — el padre se registra con el token (público).

---

## 2. La gran idea: Arquitectura Hexagonal + Seguridad por Capas

La misma arquitectura hexagonal de HU-01 aplica aquí, con una particularidad de seguridad importante:

```
┌─────────────────────────────────────────────────────────────────┐
│  MUNDO EXTERIOR (HTTP, Base de Datos, Tests)                    │
├─────────────────────────────────────────────────────────────────┤
│  ADAPTADORES                                                    │
│  - API: GenerarOTPView (autenticado) / RegistroPadreView (público) │
│  - DB: OTPTokenORM, VinculoPadreEstudianteORM                   │
├─────────────────────────────────────────────────────────────────┤
│  PUERTOS                                                        │
│  - IOTPTokenRepository: guardar / buscar_por_hash / marcar_usado │
│  - IVinculoRepository: guardar                                  │
├─────────────────────────────────────────────────────────────────┤
│  CAPA DE APLICACIÓN                                             │
│  - GenerarOTPHandler: genera el raw token, guarda solo el hash  │
│  - VincularPadreHandler: valida OTP → crea padre → crea vínculo │
├─────────────────────────────────────────────────────────────────┤
│  DOMINIO (NÚCLEO PURO)                                          │
│  - TokenOTP: qué es un token (hash, vigencia, uso único)        │
│  - VinculoPadreEstudiante: la relación padre–estudiante         │
└─────────────────────────────────────────────────────────────────┘
```

**Invariante de seguridad crítico:** El token raw (`secrets.token_urlsafe(16)`) se genera en memoria, se retorna al Admin en la respuesta HTTP, y **nunca toca la base de datos**. Solo el SHA-256 del token se persiste. Incluso si la base de datos se filtra, los hashes son inútiles sin el original.

---

## 3. Los archivos creados y su rol

### 3.1 Capa de Dominio — `at360/domain/vinculo.py`

```python
@dataclass(frozen=True)
class TokenOTP:
    id: int | None
    token_hash: str       # SHA-256 hex del token raw — el raw JAMÁS se persiste
    estudiante_id: int
    valid_until: datetime
    usado: bool

    def esta_vencido(self, ahora: datetime) -> bool:
        return ahora > self.valid_until

@dataclass(frozen=True)
class VinculoPadreEstudiante:
    id: int | None
    padre_id: int
    estudiante_id: int
    vinculado_en: datetime
    activo: bool = True
```

**¿Qué son estas clases?** Representan conceptos de negocio puros:
- `TokenOTP` encapsula la lógica de expiración en `esta_vencido()` — el Caso de Uso no hace `datetime.now() > token.valid_until` manualmente, sino que pregunta `otp.esta_vencido(ahora)`. Esto es **encapsulamiento de dominio**.
- `frozen=True` en ambas garantiza inmutabilidad: nadie puede modificar un token o un vínculo después de crearlo — hay que crear uno nuevo.

---

### 3.2 Puertos — `at360/ports/repositories.py`

```python
class IOTPTokenRepository(ABC):
    @abstractmethod
    def guardar(self, token: TokenOTP) -> TokenOTP: ...
    @abstractmethod
    def buscar_por_hash(self, token_hash: str) -> TokenOTP | None: ...
    @abstractmethod
    def marcar_usado(self, token_id: int) -> TokenOTP: ...

class IVinculoRepository(ABC):
    @abstractmethod
    def guardar(self, vinculo: VinculoPadreEstudiante) -> VinculoPadreEstudiante: ...
```

**¿Por qué `buscar_por_hash` recibe el hash y no el token raw?**  
Porque el repositorio (adaptador de DB) nunca debe recibir el token raw. La conversión `raw → hash` ocurre en la capa de aplicación, antes de llamar al repositorio. El repositorio solo conoce hashes — jamás tokens en claro.

---

### 3.3 Capa de Aplicación — `at360/application/commands/`

#### `generar_otp.py` — Generación segura del token

```python
class GenerarOTPHandler:
    OTP_VIGENCIA_HORAS = 72

    def handle(self, command: GenerarOTPCommand) -> str:
        raw_token = secrets.token_urlsafe(16)   # 128 bits de entropía
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

        otp = TokenOTP(
            id=None,
            token_hash=token_hash,              # solo el hash va a la DB
            estudiante_id=command.estudiante_id,
            valid_until=datetime.now(tz=timezone.utc) + timedelta(hours=72),
            usado=False,
        )
        self._otp_repo.guardar(otp)
        return raw_token                        # el raw se retorna al Admin, nunca se persiste
```

**¿Qué hace `secrets.token_urlsafe(16)`?** Genera 16 bytes de aleatoriedad criptográfica (128 bits), codificados en Base64-URL. Esto cumple el criterio de aceptación: "al menos 128 bits de entropía".

#### `vincular_padre.py` — Validación y vinculación

```python
class VincularPadreHandler:
    def handle(self, command: VincularPadreCommand) -> tuple[Usuario, VinculoPadreEstudiante]:
        # 1. Busca el OTP por hash (nunca por raw)
        token_hash = hashlib.sha256(command.raw_token.encode()).hexdigest()
        otp = self._otp_repo.buscar_por_hash(token_hash)

        if otp is None:
            raise TokenInvalidoError(...)
        if otp.esta_vencido(datetime.now(tz=timezone.utc)):
            raise TokenVencidoError(...)
        if otp.usado:
            raise TokenYaUtilizadoError(...)

        # 2. Crea la cuenta del padre
        padre = Usuario(rol=RolUsuario.PADRE, nivel_acceso=NivelAcceso.ESTUDIANTE, ...)
        padre_guardado = self._usuario_repo.guardar(padre)

        # 3. Marca el OTP como usado (previene replay attacks)
        self._otp_repo.marcar_usado(otp.id)

        # 4. Crea el vínculo padre–estudiante
        vinculo = VinculoPadreEstudiante(
            padre_id=padre_guardado.id,
            estudiante_id=otp.estudiante_id,
            vinculado_en=datetime.now(tz=timezone.utc),
        )
        self._vinculo_repo.guardar(vinculo)

        # 5. Auditoría
        self._auditoria.registrar(evento='PADRE_VINCULADO', ...)

        return padre_guardado, vinculo_guardado
```

**Orden de operaciones:** Primero se marca el OTP como usado y *después* se crea el vínculo. Esto previene que, si el guardado del vínculo falla, el OTP quede "flotando" disponible para un segundo intento.

---

### 3.4 Adaptador de Base de Datos — `at360/adapters/db/vinculos/`

#### `models.py` — Los ORM

```python
class OTPTokenORM(models.Model):
    token_hash    = models.CharField(max_length=64, unique=True)  # SHA-256 → 64 hex chars
    estudiante_id = models.IntegerField()
    valid_until   = models.DateTimeField()
    usado         = models.BooleanField(default=False)
    creado_en     = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'vinculos'
        indexes = [models.Index(fields=['token_hash'])]

class VinculoPadreEstudianteORM(models.Model):
    padre_id      = models.IntegerField()
    estudiante_id = models.IntegerField()
    vinculado_en  = models.DateTimeField()
    activo        = models.BooleanField(default=True)
    revocado_en   = models.DateTimeField(null=True, blank=True)
    razon_revocacion = models.TextField(null=True, blank=True)

    class Meta:
        app_label = 'vinculos'
        unique_together = [['padre_id', 'estudiante_id']]
```

**Nota de seguridad:** El campo `token_hash` tiene `unique=True` para evitar colisiones. El índice en `token_hash` garantiza que `buscar_por_hash()` sea O(log n) — eficiente para búsquedas frecuentes. **No hay ningún campo `token_raw` en ningún modelo.** Eso es la Ley 1581 en código.

---

### 3.5 Adaptador de API — `at360/adapters/api/vinculos/`

#### `views.py` — Dos endpoints con niveles de autenticación distintos

```python
class GenerarOTPView(APIView):
    permission_classes = [IsAuthenticated]  # requiere JWT de AdminTI

    def post(self, request):
        actor = resolve_domain_user(request.user)
        if actor.rol != RolUsuario.ADMIN_TI:
            return Response({'detail': '...'}, status=403)
        # ...

class RegistroPadreView(APIView):
    permission_classes = [AllowAny]  # el OTP ES la autenticación

    def post(self, request):
        # El token raw viene en el body; el handler lo hashea internamente
        # ...
        # Al final, genera un JWT para el padre recién creado:
        refresh = RefreshToken.for_user(padre_orm)
        return Response({'access': str(refresh.access_token), ...}, status=201)
```

**¿Por qué `AllowAny` en `RegistroPadreView`?** El padre no tiene cuenta todavía — no puede autenticarse con JWT. El OTP mismo es su credencial de autenticación para este paso. Una vez registrado, recibe su JWT en la respuesta.

---

## 4. El flujo completo de una petición HTTP

### Flujo 1: Admin genera el OTP

```
Admin: POST /api/v1/vinculos/generar-otp/ { "estudiante_id": 42 }
        │
        ├─ JWT Middleware valida el token del Admin
        ├─ resolve_domain_user(request.user) → Usuario(rol='AdminTI')
        ├─ RBAC: solo AdminTI puede continuar
        ├─ GenerarOTPHandler.handle(command)
        │    ├─ secrets.token_urlsafe(16) → raw_token (en memoria)
        │    ├─ SHA-256(raw_token) → token_hash
        │    ├─ OTPTokenORM.objects.create(token_hash=hash, ...) → DB
        │    └─ return raw_token  ← nunca se guarda en DB
        │
Response 201: { "token": "kXj2...", "valid_until": "2026-05-23T..." }
```

### Flujo 2: Padre se vincula con el OTP

```
Padre: POST /api/v1/vinculos/registro-padre/ { "token": "kXj2...", "correo": "...", ... }
        │
        ├─ AllowAny (sin JWT requerido)
        ├─ VincularPadreHandler.handle(command)
        │    ├─ SHA-256(raw_token) → token_hash
        │    ├─ OTPTokenORM.objects.get(token_hash=hash)
        │    │    ├─ No existe → TokenInvalidoError → 400
        │    │    ├─ Vencido → TokenVencidoError → 400
        │    │    └─ Ya usado → TokenYaUtilizadoError → 400
        │    ├─ Crea UsuarioORM(rol='Padre', nivel_acceso=1)
        │    ├─ OTPTokenORM.update(usado=True)
        │    ├─ VinculoPadreEstudianteORM.objects.create(...)
        │    └─ LogAuditoriaORM.objects.create(evento='PADRE_VINCULADO')
        │
        ├─ RefreshToken.for_user(padre_orm) → genera JWT
        │
Response 201: { "access": "eyJ...", "padre": { "id": 5, "rol": "Padre", ... } }
```

---

## 5. ¿Cómo sé que todo funciona? Los Tests

### Tests de dominio (sin base de datos — puro Python)

```python
def test_otp_esta_vencido_retorna_true_si_expiro():
    otp = TokenOTP(
        id=1, token_hash='abc', estudiante_id=1,
        valid_until=datetime.now(tz=timezone.utc) - timedelta(hours=1),
        usado=False,
    )
    assert otp.esta_vencido(datetime.now(tz=timezone.utc)) is True

def test_otp_frozen_no_permite_modificacion():
    otp = TokenOTP(id=1, token_hash='abc', ...)
    with pytest.raises(FrozenInstanceError):
        otp.usado = True  # inmutable — esto lanza error
```

### Tests de aceptación (con Neon PostgreSQL real)

| Test | Scenario Gherkin verificado |
|---|---|
| `test_admin_genera_otp_retorna_token_raw` | Scenario 1: generación segura |
| `test_dos_otps_son_distintos` | Scenario 2: aleatoriedad criptográfica |
| `test_registro_padre_exitoso` | Scenario 3: vinculación exitosa |
| `test_token_invalido_devuelve_400` | Scenario 4: token inválido |
| `test_token_vencido_devuelve_400` | Scenario 5: token vencido |
| `test_token_ya_usado_devuelve_400` | Scenario 6: token ya utilizado |

**Resultado: 8/8 PASSED** (incluye tests de invariantes de dominio).

---

## 6. La base de datos: Neon PostgreSQL

Las tablas creadas por la migración `0001_initial.py` de la app `vinculos`:

| Tabla | Columnas clave |
|---|---|
| `vinculos_otptokenorm` | `token_hash` (SHA-256, 64 chars, unique, indexed), `estudiante_id`, `valid_until`, `usado` |
| `vinculos_vinculopadreestudianteorm` | `padre_id`, `estudiante_id`, `vinculado_en`, `activo`, `revocado_en`, `razon_revocacion` |

**Migración `0002`** (añadida por HU-04): agrega `activo`, `revocado_en` y `razon_revocacion` a `VinculoPadreEstudianteORM`.

---

## 7. Resumen de archivos y su rol

| Archivo | Capa | Qué hace |
|---|---|---|
| `at360/domain/vinculo.py` | Dominio | `TokenOTP` y `VinculoPadreEstudiante` (dataclasses frozen, Python puro) |
| `at360/ports/repositories.py` | Puerto | `IOTPTokenRepository`, `IVinculoRepository` — contratos de repositorios |
| `at360/application/commands/generar_otp.py` | Aplicación | Genera raw token, hashea con SHA-256, persiste solo el hash |
| `at360/application/commands/vincular_padre.py` | Aplicación | Valida OTP → crea padre → marca usado → crea vínculo → audita |
| `at360/adapters/db/vinculos/apps.py` | Adaptador DB | `VinculosConfig` con `label='vinculos'` |
| `at360/adapters/db/vinculos/models.py` | Adaptador DB | `OTPTokenORM` + `VinculoPadreEstudianteORM` |
| `at360/adapters/db/vinculos/repositories.py` | Adaptador DB | Implementa los puertos con `_to_domain()` |
| `at360/adapters/db/vinculos/migrations/` | Adaptador DB | Crea las tablas en Neon PostgreSQL |
| `at360/adapters/api/vinculos/serializers.py` | Adaptador API | `GenerarOTPSerializer`, `RegistroPadreSerializer` (sin ModelSerializer) |
| `at360/adapters/api/vinculos/views.py` | Adaptador API | `GenerarOTPView` (autenticado), `RegistroPadreView` (AllowAny) |
| `at360/adapters/api/vinculos/urls.py` | Adaptador API | Mapea rutas a las views |
| `tests/hu02/test_vinculos_api.py` | Tests | 8 tests de aceptación (Gherkin → pytest) contra Neon |

---

## 8. Decisiones de diseño importantes

### ¿Por qué el raw token se pasa por HTTP si podría interceptarse?

El canal HTTP está protegido por TLS (HTTPS en producción). El riesgo real no es la transmisión sino el almacenamiento permanente: si el raw token quedara en DB, una brecha expondrá todos los tokens. Al almacenar solo el hash, una brecha en DB es inútil sin el raw — que ya fue consumido y descartado.

### ¿Por qué `nivel_acceso=NivelAcceso.ESTUDIANTE` para el padre?

Los padres tienen acceso nivel 1 (el mismo que los estudiantes), que es el mínimo. Esto limita qué APIs pueden llamar: solo pueden consultar información de su hijo, no registrar alertas ni ver datos de otros estudiantes.

### ¿Por qué `AllowAny` en el endpoint de registro y no una apikey?

El token OTP es más seguro que una apikey estática: es efímero (72h), de uso único y específico para un estudiante. Una apikey pública sería reutilizable por cualquiera que la capturara.

### ¿Por qué `secrets.token_urlsafe` en lugar de `uuid4`?

`uuid4` tiene 122 bits de aleatoriedad pero su formato es conocido (guiones, longitud fija). `secrets.token_urlsafe(16)` es más compacto y diseñado específicamente para tokens de seguridad por la librería estándar de Python.

---

*Documento generado al completar HU-02 del Sprint 1 — Alerta Temprana 360*  
*Fecha: 2026-05-20 | Autor: Joan Michael Murillo Saenz (SM + Backend Developer)*
