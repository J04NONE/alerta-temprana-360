# HU-15 — Recuperación de Contraseña (OPC Token SHA-256)
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.  
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

Un **Docente o Coordinador** olvidó su contraseña y necesita recuperarla. El sistema debe:

1. Recibir el correo institucional del usuario.
2. Generar un **token de un solo uso** con vigencia de **1 hora**.
3. Enviar el token al correo del usuario (sin revelar si el correo existe — principio de seguridad).
4. Permitir al usuario restablecer su contraseña presentando el token + el correo.
5. **Invalidar el token** inmediatamente después de usarlo.
6. **Invalidar todos los tokens anteriores** cuando se solicita uno nuevo (evitar tokens "flotantes").

El resultado son dos endpoints:
- `POST /api/v1/password-reset/request/` — solicita el token
- `POST /api/v1/password-reset/confirm/` — usa el token para cambiar la contraseña

---

## 2. El concepto clave: OPC Token (One-time Password with Cryptographic hash)

### El problema de seguridad

Si guardáramos el token en texto plano en la base de datos, una fuga de datos exponendría **todos los tokens activos** — un atacante podría restablecer la contraseña de todos los usuarios. La solución es guardar solo el **hash SHA-256 del token**, nunca el token en sí.

```
Usuario recibe:        "AbCdEfGhIjKlMnOpQrStUvWxYz123456-raw"  (texto plano)
Base de datos guarda:  "3a7f2c9d8e1b4a5f6c7d8e9f0a1b2c3d..."  (SHA-256 del token)
```

Si la base de datos es comprometida, el atacante solo tiene hashes — sin el token original, el hash es inútil. Cuando el usuario presenta su token, el sistema lo hashea y compara contra el hash guardado.

### ¿Por qué 1 hora de vigencia?

La recuperación de contraseñas es una operación de seguridad sensible. Un token que no caduca puede ser usado horas o días después si el correo del usuario fue comprometido. Una hora es el estándar de la industria para operaciones de este tipo (ver OWASP Authentication Cheat Sheet).

### ¿Por qué respuesta genérica (200 para correo inexistente)?

Si la API respondiera `404 - Correo no registrado`, un atacante podría enumerar qué correos están registrados en el sistema (técnica llamada **user enumeration**). Bajo la Ley 1581 de Habeas Data, revelar si un correo está o no en el sistema es una fuga de información. La solución es siempre retornar 200 con el mismo mensaje genérico, independientemente de si el correo existe.

---

## 3. La gran idea: Patrón Command (CQRS)

HU-15 usa el patrón **Command + Handler** en lugar del patrón Use Case. La diferencia es sutil pero importante:

| Patrón | Cuándo usar | Retorno |
|---|---|---|
| **Use Case** | Operaciones que retornan un objeto de dominio (ej: alerta creada) | Objeto de dominio |
| **Command + Handler** | Operaciones de escritura que no necesitan retornar estado de dominio | `None` o valor primitivo |

`SolicitarResetHandler` retorna solo el `raw_token` (string primitivo) para enviarlo por correo — no retorna un objeto `TokenReset` de dominio. `RestablecerHandler` no retorna nada (solo cambia el estado). Por eso son Commands y no Use Cases.

```
┌─────────────────────────────────────────────────────────────────┐
│  MUNDO EXTERIOR (HTTP, Correo electrónico)                      │
├─────────────────────────────────────────────────────────────────┤
│  ADAPTADORES                                                    │
│  - API: SolicitarResetView + RestablecerView (AllowAny)         │
│  - DB: DjangoOpcTokenResetRepository → OpcTokenResetORM         │
│  - DB: DjangoUsuarioRepository → UsuarioORM                     │
│  - Correo: Django send_mail() (fail_silently=True)              │
├─────────────────────────────────────────────────────────────────┤
│  PUERTOS                                                        │
│  - IUsuarioRepository: existe_por_correo + actualizar_contrasena│
│  - IOpcTokenResetRepository: guardar + buscar_por_hash +        │
│    marcar_usado + invalidar_tokens_anteriores                   │
├─────────────────────────────────────────────────────────────────┤
│  CAPA DE APLICACIÓN (COMMANDS)                                  │
│  - SolicitarResetCommand + SolicitarResetHandler                │
│  - RestablecerCommand + RestablecerHandler                      │
├─────────────────────────────────────────────────────────────────┤
│  DOMINIO (NÚCLEO PURO)                                          │
│  - TokenReset: dataclass frozen con esta_vencido()              │
└─────────────────────────────────────────────────────────────────┘
```

---

## 4. Los archivos creados

### 4.1 Dominio — `at360/domain/recuperar_contrasena.py`

```python
@dataclass(frozen=True)
class TokenReset:
    id:         int | None
    correo:     str
    token_hash: str       # SHA-256, nunca el token en texto plano
    creado_en:  datetime | None
    expira_en:  datetime
    usado:      bool

    def esta_vencido(self, ahora: datetime) -> bool:
        return ahora > self.expira_en
```

**¿Por qué `esta_vencido()` en el dominio?** La lógica de expiración es una **regla de negocio**: "un token válido no puede haber superado su tiempo de vigencia". Si esta lógica estuviera en el handler o en la view, podría inconsistentemente aplicarse de diferentes maneras. Al ponerla en el dominio, es la única fuente de verdad.

**Zero-Django Policy:** `TokenReset` no importa Django. Es Python puro — si en el futuro se cambia de Django a FastAPI, este archivo no cambia.

---

### 4.2 Puerto ampliado — `at360/ports/repositories.py`

HU-15 añadió `IOpcTokenResetRepository`:

```python
class IOpcTokenResetRepository(ABC):
    @abstractmethod
    def guardar(self, token: TokenReset) -> TokenReset: ...

    @abstractmethod
    def buscar_por_hash(self, token_hash: str) -> TokenReset | None: ...

    @abstractmethod
    def marcar_usado(self, token_id: int) -> None: ...

    @abstractmethod
    def invalidar_tokens_anteriores(self, correo: str) -> None: ...
```

También se añadió `actualizar_contrasena()` a `IUsuarioRepository`:

```python
class IUsuarioRepository(ABC):
    # ... métodos anteriores de HU-01 ...
    @abstractmethod
    def actualizar_contrasena(self, correo: str, nueva_contrasena: str) -> None: ...
```

---

### 4.3 Commands — `at360/application/commands/recuperar_contrasena.py`

#### SolicitarResetHandler — genera y guarda el token

```python
class SolicitarResetHandler:
    VIGENCIA_HORAS = 1

    def handle(self, command: SolicitarResetCommand) -> str:
        # 1. Verificar que el correo está registrado
        if not self._usuario_repo.existe_por_correo(command.correo):
            raise CorreoNoRegistradoError('...')

        # 2. Invalidar tokens anteriores (evitar tokens flotantes)
        self._token_repo.invalidar_tokens_anteriores(command.correo)

        # 3. Generar token aleatorio seguro
        raw_token = secrets.token_urlsafe(32)  # 32 bytes → ~43 chars URL-safe
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

        # 4. Crear y guardar el token de dominio
        ahora = datetime.now(tz=timezone.utc)
        token_domain = TokenReset(
            id=None,
            correo=command.correo,
            token_hash=token_hash,        # hash, no el token
            creado_en=ahora,
            expira_en=ahora + timedelta(hours=1),
            usado=False,
        )
        self._token_repo.guardar(token_domain)

        return raw_token  # se envía por correo, nunca se guarda
```

#### RestablecerHandler — verifica y aplica el cambio

```python
class RestablecerHandler:

    def handle(self, command: RestablecerCommand) -> None:
        # 1. Calcular hash del token recibido
        token_hash = hashlib.sha256(command.raw_token.encode()).hexdigest()

        # 2. Buscar en DB por hash
        token = self._token_repo.buscar_por_hash(token_hash)
        if token is None:
            raise TokenResetInvalidoError('El token no es válido o no existe.')

        # 3. Verificar que corresponde al correo (evitar cross-user attack)
        if token.correo != command.correo:
            raise TokenResetInvalidoError('El token no corresponde a este correo.')

        # 4. Verificar expiración (regla de dominio)
        if token.esta_vencido(datetime.now(tz=timezone.utc)):
            raise TokenResetVencidoError('El token ha vencido. Solicite uno nuevo.')

        # 5. Verificar que no fue usado
        if token.usado:
            raise TokenResetYaUsadoError('Este token ya fue utilizado.')

        # 6. Actualizar contraseña e invalidar el token
        self._usuario_repo.actualizar_contrasena(command.correo, command.nueva_contrasena)
        self._token_repo.marcar_usado(token.id)
        self._token_repo.invalidar_tokens_anteriores(command.correo)
```

**¿Por qué verificar correo vs token?** Ataque cross-user: un atacante podría solicitar reset con su propio correo, conseguir un token, y luego intentar usarlo con el correo de otra persona. La verificación `token.correo != command.correo` previene este escenario.

---

### 4.4 Modelo de base de datos — `at360/adapters/db/usuarios/models.py`

```python
class OpcTokenResetORM(models.Model):
    correo     = models.EmailField()
    token_hash = models.CharField(max_length=64)  # SHA-256 → siempre 64 hex chars
    creado_en  = models.DateTimeField(auto_now_add=True)
    expira_en  = models.DateTimeField()
    usado      = models.BooleanField(default=False)

    class Meta:
        app_label = 'usuarios'
        indexes = [
            models.Index(fields=['token_hash']),           # búsqueda rápida por hash
            models.Index(fields=['correo', 'usado']),      # invalidar tokens anteriores
        ]
```

**¿Por qué el modelo está en `db/usuarios/` y no en una app separada?** Porque `OpcTokenResetORM` es una extensión del sistema de autenticación de usuarios. Está estrechamente relacionada con `UsuarioORM`. Crear una app separada para un solo modelo ORM sería sobre-ingeniería para el MVP.

**¿Por qué `max_length=64` para `token_hash`?** SHA-256 siempre produce exactamente 256 bits = 32 bytes = 64 caracteres hexadecimales. Es un tamaño fijo conocido — no necesitamos más ni menos.

---

### 4.5 Adaptador de API — `at360/adapters/api/password_reset/views.py`

#### SolicitarResetView — con respuesta de seguridad

```python
class SolicitarResetView(APIView):
    permission_classes = [AllowAny]  # No requiere autenticación (el usuario la perdió)

    def post(self, request):
        serializer = SolicitarResetSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        command = serializer.to_command()
        handler = SolicitarResetHandler(
            usuario_repo=DjangoUsuarioRepository(),
            token_repo=DjangoOpcTokenResetRepository(),
        )

        try:
            raw_token = handler.handle(command)
            self._enviar_correo(command.correo, raw_token)
        except CorreoNoRegistradoError:
            pass  # ← silenciamos el error a propósito (anti-enumeration)

        # Siempre retornamos 200 con el mismo mensaje
        return Response(
            {'detail': 'Si el correo está registrado, recibirá un enlace de recuperación.'},
            status=200,
        )
```

**¿Por qué `pass` al capturar `CorreoNoRegistradoError`?** Esta es una decisión de seguridad explícita: si el correo no existe, no hacemos nada pero tampoco lo decimos. Ambas ramas (correo existe / no existe) retornan exactamente el mismo `200 + mensaje genérico`. Esto es un patrón estándar de anti-enumeración de usuarios (OWASP A07).

---

## 5. El flujo completo de recuperación

### Paso 1 — Solicitar token

```
Usuario: POST /api/v1/password-reset/request/
         { "correo": "docente@ied.co" }
        │
        ├─ SolicitarResetSerializer.is_valid() → correo válido
        ├─ SolicitarResetCommand(correo='docente@ied.co')
        ├─ SolicitarResetHandler.handle(command)
        │    ├─ DjangoUsuarioRepository.existe_por_correo('docente@ied.co') → True
        │    ├─ invalidar_tokens_anteriores('docente@ied.co')
        │    ├─ raw_token = secrets.token_urlsafe(32) → "AbCdEf..."
        │    ├─ token_hash = SHA-256(raw_token) → "3a7f2c..."
        │    └─ OpcTokenResetORM.objects.create(correo=..., token_hash=..., expira_en=...)
        │
        └─ send_mail('docente@ied.co', f'Token: AbCdEf...')

Response 200: { "detail": "Si el correo está registrado, recibirá un enlace..." }
```

### Paso 2 — Restablecer contraseña

```
Usuario: POST /api/v1/password-reset/confirm/
         { "correo": "docente@ied.co", "token": "AbCdEf...", "nueva_contrasena": "Nuevo1234!" }
        │
        ├─ RestablecerSerializer.is_valid() → nueva_contrasena tiene 8+ chars
        ├─ RestablecerCommand(correo=..., raw_token='AbCdEf...', nueva_contrasena='Nuevo1234!')
        ├─ RestablecerHandler.handle(command)
        │    ├─ token_hash = SHA-256('AbCdEf...') → "3a7f2c..."
        │    ├─ OpcTokenResetORM.objects.get(token_hash='3a7f2c...') → token encontrado
        │    ├─ token.correo == 'docente@ied.co' → OK
        │    ├─ token.esta_vencido(ahora) → False (vigente)
        │    ├─ token.usado == False → OK
        │    ├─ UsuarioORM.set_password('Nuevo1234!'); save()
        │    ├─ OpcTokenResetORM.update(usado=True)
        │    └─ invalidar_tokens_anteriores('docente@ied.co')

Response 200: { "detail": "Contraseña actualizada correctamente. Ya puede iniciar sesión." }
```

---

## 6. ¿Cómo sé que todo funciona? Los Tests

### Tests de integración — `tests/hu15/test_password_reset.py`

```
11 tests de aceptación (con base de datos SQLite en memoria)
```

#### Clase `TestSolicitarReset` (6 tests)

| Test | Criterio verificado |
|---|---|
| `test_solicitud_con_correo_registrado_retorna_200` | Respuesta siempre 200 |
| `test_solicitud_genera_token_en_db` | OpcTokenResetORM se crea en DB |
| `test_solicitud_con_correo_no_registrado_retorna_200_mismo_mensaje` | Anti-enumeración: mismo 200 |
| `test_solicitud_invalida_devuelve_400` | Correo vacío → 400 |
| `test_solicitud_invalida_sin_correo_devuelve_400` | Payload sin campo 'correo' → 400 |
| `test_solicitud_invalida_sin_payload_devuelve_400` | Payload vacío → 400 |

#### Clase `TestRestablecer` (5 tests)

| Test | Criterio verificado |
|---|---|
| `test_restablece_contrasena_exitosamente` | Token válido → 200 |
| `test_restablece_contrasena_persiste_en_db` | Nueva contraseña funciona en `/api/token/` |
| `test_contrasena_anterior_ya_no_funciona` | Contraseña vieja → 401 |
| `test_token_invalido_devuelve_400` | Token inexistente → 400 |
| `test_token_vencido_devuelve_400` | Token expirado → 400 |
| `test_token_ya_usado_devuelve_400` | Token marcado usado → 400 |
| `test_restablecer_marca_token_usado` | `OpcTokenResetORM.usado == True` tras usar |
| `test_contrasena_corta_devuelve_400` | < 8 caracteres → 400 |
| `test_correo_no_coincide_con_token_devuelve_400` | Cross-user attack → 400 |

**¿Por qué estos tests usan base de datos y no mocks?** A diferencia de los tests de HU-08 (Python puro), estos tests verifican el flujo completo incluyendo la contraseña de Django (que usa `PBKDF2PasswordHasher` internamente). Probar que la contraseña anterior deja de funcionar requiere el sistema de autenticación real — `TestCase` de Django con SQLite en memoria es la alternativa correcta.

---

## 7. Resumen de archivos y su rol

| Archivo | Capa | Qué hace |
|---|---|---|
| `at360/domain/recuperar_contrasena.py` | Dominio | `TokenReset` dataclass + `esta_vencido()` |
| `at360/ports/repositories.py` | Puerto | `IOpcTokenResetRepository` (4 métodos) + `actualizar_contrasena()` en IUsuarioRepository |
| `at360/application/commands/recuperar_contrasena.py` | Aplicación | `SolicitarResetHandler` + `RestablecerHandler` + 5 excepciones de dominio |
| `at360/adapters/db/usuarios/models.py` | Adaptador DB | `OpcTokenResetORM` — tabla con índices en token_hash y correo |
| `at360/adapters/db/usuarios/repositories.py` | Adaptador DB | `DjangoOpcTokenResetRepository` — implementa IOpcTokenResetRepository |
| `at360/adapters/db/usuarios/migrations/0002_*.py` | Adaptador DB | Migración que crea la tabla `usuarios_opctokenresetorm` |
| `at360/adapters/api/password_reset/serializers.py` | Adaptador API | `SolicitarResetSerializer` + `RestablecerSerializer` (min 8 chars contraseña) |
| `at360/adapters/api/password_reset/views.py` | Adaptador API | `SolicitarResetView` (anti-enum) + `RestablecerView` |
| `at360/adapters/api/password_reset/urls.py` | Adaptador API | Rutas `/request/` y `/confirm/` |
| `templates/auth/password_reset_request.html` | Frontend | Formulario de solicitud de token |
| `templates/auth/password_reset_confirm.html` | Frontend | Formulario de nueva contraseña |
| `tests/hu15/test_password_reset.py` | Tests | 11 tests de integración con Django TestCase |

---

## 8. Decisiones de diseño importantes

### ¿Por qué `fail_silently=True` en el envío de correo?

El envío de correo es un sistema externo. Si el servidor SMTP no está configurado (en desarrollo) o falla momentáneamente (en producción), la operación de guardar el token **ya ocurrió**. Si `send_mail` lanzara una excepción, la view retornaría un 500, confundiendo al usuario (el token se generó, pero el correo no se envió). `fail_silently=True` garantiza que el endpoint siempre responda 200 y que el fallo del SMTP no afecte la UX. El monitoreo del sistema detectaría fallas sistemáticas en el SMTP.

### ¿Por qué `secrets.token_urlsafe(32)` en lugar de `uuid4()`?

`uuid4()` genera identificadores únicos pero **no está diseñado para ser impredecible desde el punto de vista criptográfico**. Aunque en la práctica es difícil de predecir, las buenas prácticas de seguridad exigen usar `secrets.token_urlsafe()` para tokens de autenticación — está diseñado específicamente para este caso (genera 32 bytes de entropía criptográficamente segura). `uuid4()` es para identificadores únicos, no para secretos.

### ¿Por qué no hay endpoint de verificación de token?

Algunos sistemas ofrecen un endpoint `GET /verify-token/?token=...` para validar el token antes de presentar el formulario de nueva contraseña. No se implementó porque expone el token en la URL (queda en logs del servidor y en el historial del navegador). El flujo correcto es presentar el formulario y validar el token solo al momento de enviar la nueva contraseña.

---

*Documento generado al completar HU-15 — Sprint 2 — Alerta Temprana 360*  
*Fecha: 2026-05-21 | Autor: Joan Michael Murillo Saenz (SM + Backend Developer)*  
*Implementado por: Iván — OPC Token SHA-256 + Django password reset flow*
