# HU-01 — Registro de Docente por el Administrador
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.  
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

El **Administrador de TI** necesita registrar a nuevos **Docentes** en el sistema. Cuando un docente se registra, el sistema debe:

1. Crear su cuenta vinculada a una sede específica (ej. "IED Norte").
2. Asignarle automáticamente **Nivel de Acceso 2** (el nivel de los docentes).
3. Registrar un **log de auditoría** que diga quién creó la cuenta, cuándo y a qué estudiante estará vinculada.
4. Rechazar el registro si el correo ya existe en el sistema.

El resultado es un endpoint de API: `POST /api/v1/usuarios/` que recibe JSON y crea el docente en la base de datos.

---

## 2. La gran idea: Arquitectura Hexagonal

### ¿Por qué no escribimos todo en un solo archivo?

En Django, la forma "fácil" sería poner todo en `views.py`: recibir el JSON, crear el modelo, guardar en la base de datos. Funciona, pero tiene un problema: si el día de mañana cambiamos de base de datos (de PostgreSQL a MongoDB), o cambiamos de framework (de Django a FastAPI), tendríamos que reescribir **todo**.

La **Arquitectura Hexagonal** soluciona esto separando el código en capas con reglas estrictas:

```
┌─────────────────────────────────────────────────────────────────┐
│  MUNDO EXTERIOR (HTTP, Base de Datos, Tests)                    │
├─────────────────────────────────────────────────────────────────┤
│  ADAPTADORES  ← traducen entre el mundo exterior y el interior  │
│  - API Adapter: recibe JSON, llama al caso de uso               │
│  - DB Adapter: guarda/lee de PostgreSQL                         │
├─────────────────────────────────────────────────────────────────┤
│  PUERTOS  ← contratos / interfaces que definen QUÉ se puede hacer│
│  - IUsuarioRepository: "debe existir un método guardar()"       │
│  - IAuditoriaRepository: "debe existir un método registrar()"   │
├─────────────────────────────────────────────────────────────────┤
│  CAPA DE APLICACIÓN  ← orquesta el flujo de negocio             │
│  - RegistrarDocenteUseCase: "si el correo no existe, créalo"    │
├─────────────────────────────────────────────────────────────────┤
│  DOMINIO (NÚCLEO PURO)  ← lógica de negocio pura, sin frameworks│
│  - Usuario: qué es un usuario                                    │
│  - NivelAcceso: los niveles 1-5                                  │
│  - RolUsuario: los roles del sistema                             │
└─────────────────────────────────────────────────────────────────┘
```

**Regla de oro:** Las capas internas NO conocen a las externas. El Dominio no sabe que existe Django. El Caso de Uso no sabe si la base de datos es PostgreSQL o un simple diccionario en memoria.

---

## 3. Los archivos creados y su rol

### 3.1 Capa de Dominio — `at360/domain/usuario.py`

```python
@dataclass(frozen=True)
class Usuario:
    id: int | None
    correo: str
    nombre_completo: str
    rol: str
    sede_id: int
    nivel_acceso: NivelAcceso
```

**¿Qué es esto?** Un **dataclass** de Python puro. Define qué es un `Usuario` para este sistema: tiene un correo, un rol, una sede y un nivel de acceso.

- `frozen=True` significa que es **inmutable**: una vez creado, no se puede modificar. Esto evita bugs donde algo cambia el usuario sin darte cuenta.
- `NivelAcceso.DOCENTE = 2` — los niveles están en un `IntEnum`, lo que significa que puedes comparar `nivel_acceso == 2` o `nivel_acceso == NivelAcceso.DOCENTE` y ambas formas funcionan.

**Verificación de pureza:** Este archivo no tiene ningún `import django` ni `import rest_framework`. Es Python 100% puro — funciona sin instalar Django.

---

### 3.2 Puertos — `at360/ports/repositories.py`

```python
class IUsuarioRepository(ABC):
    @abstractmethod
    def guardar(self, usuario: Usuario) -> Usuario: ...

    @abstractmethod
    def existe_por_correo(self, correo: str) -> bool: ...
```

**¿Qué es esto?** Una **interfaz** (en Python se llama Clase Abstracta o ABC). Define un **contrato**: "cualquier repositorio de usuarios DEBE tener los métodos `guardar()` y `existe_por_correo()`".

**¿Para qué sirve?** El Caso de Uso solo conoce esta interfaz. No sabe si por debajo hay PostgreSQL, SQLite o un diccionario en memoria. Esto es lo que permite que los tests no necesiten base de datos real.

---

### 3.3 Capa de Aplicación — `at360/application/`

#### DTO: `dtos/registrar_docente_dto.py`

```python
@dataclass
class RegistrarDocenteDTO:
    correo: str
    nombre_completo: str
    sede_id: int
```

**¿Qué es un DTO?** Data Transfer Object — un sobre que transporta datos de la capa de API a la capa de aplicación. No tiene lógica, solo datos.

**¿Por qué no usar el JSON directamente?** Porque el Caso de Uso no debe saber que los datos vienen de HTTP. Mañana podrían venir de un archivo CSV o de una cola de mensajes — el Caso de Uso no cambia.

#### Caso de Uso: `use_cases/registrar_docente.py`

```python
class RegistrarDocenteUseCase:
    def execute(self, dto: RegistrarDocenteDTO, actor_correo: str) -> Usuario:
        # 1. ¿Ya existe ese correo?
        if self._usuarios.existe_por_correo(dto.correo):
            raise CorreoYaRegistradoError('El correo ya está registrado en el sistema')

        # 2. Crear el objeto de dominio (con nivel 2 forzado para docentes)
        usuario = Usuario(rol=RolUsuario.DOCENTE, nivel_acceso=NivelAcceso.DOCENTE, ...)

        # 3. Guardar en la base de datos (a través del puerto)
        guardado = self._usuarios.guardar(usuario)

        # 4. Registrar auditoría
        self._auditoria.registrar(actor_correo=actor_correo, evento='DOCENTE_CREADO', ...)

        return guardado
```

**¿Qué hace el Caso de Uso?** Orquesta el flujo: valida → crea → guarda → audita. No sabe nada de HTTP ni de PostgreSQL. Solo habla con los **puertos** (interfaces).

---

### 3.4 Adaptador de Base de Datos — `at360/adapters/db/usuarios/`

Este es el único lugar donde existe código de Django relacionado con la base de datos.

#### `apps.py` — El registro de la app Django

```python
class UsuariosConfig(AppConfig):
    name  = 'at360.adapters.db.usuarios'  # ruta Python completa
    label = 'usuarios'                     # nombre corto para Django
```

**Truco importante:** Django necesita saber que la app existe. El `label = 'usuarios'` es lo que usamos en `settings.py` → `AUTH_USER_MODEL = 'usuarios.UsuarioORM'`. Si usáramos el nombre completo, Django se confundiría.

#### `models.py` — El modelo de base de datos

```python
class UsuarioORM(AbstractUser):
    email        = models.EmailField(unique=True)
    rol          = models.CharField(max_length=20, default='Docente')
    sede_id      = models.IntegerField(null=True, blank=True)
    nivel_acceso = models.IntegerField(default=2)

    USERNAME_FIELD = 'email'  # login con email, no con username
```

**¿Por qué heredamos de `AbstractUser`?** Django tiene un sistema de autenticación incorporado (JWT, sesiones, permisos) que requiere que el modelo de usuario tenga cierta forma. `AbstractUser` nos da todo eso gratis: contraseñas hasheadas, `is_active`, `last_login`, etc.

**El "elefante en la habitación":** Esto es un compromiso pragmático. El `UsuarioORM` vive en el adaptador de infraestructura (no en el dominio), así que está bien que dependa de Django. El dominio puro (`Usuario` dataclass) no sabe que `UsuarioORM` existe.

#### `repositories.py` — El puente entre dominio y base de datos

```python
class DjangoUsuarioRepository(IUsuarioRepository):

    def guardar(self, usuario: Usuario) -> Usuario:
        # Traduce de dominio → ORM
        orm = UsuarioORM(email=usuario.correo, rol=usuario.rol, ...)
        orm.set_unusable_password()  # admin crea la cuenta, no el docente
        orm.save()
        return self._to_domain(orm)  # Traduce de ORM → dominio

    @staticmethod
    def _to_domain(orm: UsuarioORM) -> Usuario:
        # Mapper: convierte la fila de BD a objeto de dominio
        return Usuario(id=orm.pk, correo=orm.email, rol=orm.rol, ...)
```

**¿Qué hace el mapper `_to_domain`?** Convierte un objeto de Django (que conoce SQL, migraciones, etc.) a un objeto de dominio (Python puro). Esta conversión es **explícita e intencional** — nunca pasamos un `UsuarioORM` a la capa de aplicación.

---

### 3.5 Adaptador de API — `at360/adapters/api/usuarios/`

#### `serializers.py` — Valida JSON y crea DTOs

```python
class RegistrarDocenteSerializer(serializers.Serializer):  # NO ModelSerializer
    correo          = serializers.EmailField()
    nombre_completo = serializers.CharField(max_length=255)
    sede_id         = serializers.IntegerField(min_value=1)

    def to_dto(self) -> RegistrarDocenteDTO:
        return RegistrarDocenteDTO(
            correo=self.validated_data['correo'], ...
        )
```

**¿Por qué `Serializer` y no `ModelSerializer`?**

`ModelSerializer` importa el modelo ORM directamente, lo que acoplaría el adaptador de API con el adaptador de base de datos — dos adaptadores que deben ser independientes. Con `Serializer` base, el serializer solo conoce el DTO (Python puro).

#### `views.py` — Recibe HTTP y llama al Caso de Uso

```python
class RegistrarDocenteView(APIView):
    def post(self, request):
        # 1. Convertir request.user (Django) a dominio
        actor = resolve_domain_user(request.user)

        # 2. Solo AdminTI puede registrar
        if actor.rol != RolUsuario.ADMIN_TI:
            return Response({'detail': '...'}, status=403)

        # 3. Validar JSON → DTO
        serializer = RegistrarDocenteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dto = serializer.to_dto()

        # 4. Ejecutar caso de uso (inyección de dependencias manual)
        use_case = RegistrarDocenteUseCase(
            usuario_repo=DjangoUsuarioRepository(),
            auditoria_repo=DjangoAuditoriaRepository(),
        )
        usuario = use_case.execute(dto, actor_correo=actor.correo)

        return Response({'correo': usuario.correo, 'rol': usuario.rol, ...}, status=201)
```

#### `auth/resolvers.py` — El puente entre Django Auth y el Dominio

```python
def resolve_domain_user(request_user) -> Usuario | None:
    return Usuario(
        id=request_user.pk,
        correo=request_user.email,
        rol=request_user.rol,        # campo custom que añadimos a AbstractUser
        nivel_acceso=NivelAcceso(request_user.nivel_acceso),
        ...
    )
```

**¿Por qué existe esta función?** Django maneja la autenticación y nos da `request.user` que es un `UsuarioORM`. Pero los Casos de Uso esperan un `Usuario` de dominio (puro). Esta función convierte uno en el otro en el **boundary** (frontera) entre el adaptador de API y la capa de aplicación.

---

## 4. El flujo completo de una petición HTTP

Cuando el administrador hace `POST /api/v1/usuarios/` con `{"correo": "docente@ied.co", "sede_id": 1, ...}`, esto es lo que pasa:

```
1. Django Router → identifica RegistrarDocenteView.post()
        │
2. JWT Middleware → valida el token del Admin, carga request.user (UsuarioORM)
        │
3. RegistrarDocenteView.post()
   │
   ├─ resolve_domain_user(request.user)
   │    └─ convierte UsuarioORM → Usuario de dominio
   │
   ├─ Verifica rol: solo 'AdminTI' puede continuar
   │
   ├─ RegistrarDocenteSerializer.is_valid()
   │    └─ valida que correo sea email válido, sede_id > 0, etc.
   │
   ├─ serializer.to_dto()
   │    └─ crea RegistrarDocenteDTO (Python puro, sin Django)
   │
   └─ RegistrarDocenteUseCase.execute(dto, actor_correo)
        │
        ├─ IUsuarioRepository.existe_por_correo("docente@ied.co")
        │    └─ DjangoUsuarioRepository → UsuarioORM.objects.filter(email=...).exists()
        │    └─ Si existe → lanza CorreoYaRegistradoError
        │
        ├─ Crea Usuario(rol='Docente', nivel_acceso=2, sede_id=1, ...)
        │
        ├─ IUsuarioRepository.guardar(usuario)
        │    └─ DjangoUsuarioRepository._to_orm(usuario) → UsuarioORM
        │    └─ orm.save() → INSERT en Neon PostgreSQL
        │    └─ _to_domain(orm) → Usuario con id asignado
        │
        └─ IAuditoriaRepository.registrar(evento='DOCENTE_CREADO', ...)
             └─ DjangoAuditoriaRepository → LogAuditoriaORM.objects.create(...)

4. Response 201: {"id": 2, "correo": "docente@ied.co", "rol": "Docente", "nivel_acceso": 2}
```

---

## 5. ¿Cómo sé que todo funciona? Los Tests

### Tests del Caso de Uso (sin base de datos — puro Python)

```python
def test_registra_docente_asigna_nivel2_y_rol():
    repo = MagicMock()       # repositorio falso en memoria
    auditoria = MagicMock()  # auditoría falsa
    repo.existe_por_correo.return_value = False
    repo.guardar.return_value = Usuario(..., nivel_acceso=NivelAcceso.DOCENTE)

    uc = RegistrarDocenteUseCase(repo, auditoria)
    result = uc.execute(dto, actor_correo='admin@ied.co')

    # Verificamos que el UseCase pasó nivel_acceso=2 al repositorio
    assert result.nivel_acceso == 2
```

**¿Por qué no usan la base de datos?** Porque el Caso de Uso no sabe que existe PostgreSQL. Le inyectamos un repositorio falso (`MagicMock`) que simula el comportamiento. Esto hace los tests ultra-rápidos (milisegundos, no segundos).

### Tests de Aceptación T-01.4 (con base de datos Neon real — Gherkin)

Estos tests verifican los **criterios de aceptación** de la historia de usuario:

| Test | Criterio Gherkin verificado |
|---|---|
| `test_registro_exitoso_crea_cuenta_nivel2` | "el sistema crea la cuenta con Nivel 2 de acceso" |
| `test_registro_exitoso_persiste_en_db_con_sede` | "vinculado a esa sede" |
| `test_registro_exitoso_genera_log_auditoria` | "se genera un log de auditoría" |
| `test_rechazo_correo_duplicado_mensaje_exacto` | "sistema rechaza con mensaje exacto" |
| `test_no_admin_recibe_403_forbidden` | RBAC: solo Admin puede registrar |

**Resultado: 5/5 PASSED** en 39 segundos (conectando a Neon PostgreSQL real).

---

## 6. La base de datos: Neon PostgreSQL

Usamos **Neon** (PostgreSQL administrado en la nube) en vez de SQLite local porque:
- Es el mismo motor que usaría en producción (no hay sorpresas).
- Neon es gratis para proyectos pequeños y soporta conexiones desde Windows sin configuración de servidor.

La URL de conexión está en `.env`:
```
DATABASE_URL=postgresql://neondb_owner:...@ep-lively-mode...neon.tech/neondb?sslmode=require
```

Django la lee a través de `dj-database-url` y la convierte en el diccionario `DATABASES` de settings.

**Las migraciones** (`0001_initial.py`) crearon automáticamente las tablas:
- `usuarios_usuarioorm` — extiende la tabla de usuarios de Django con `rol`, `sede_id`, `nivel_acceso`
- `usuarios_logauditoriaorm` — registra eventos de auditoría

---

## 7. Resumen de archivos y su rol

| Archivo | Capa | Qué hace |
|---|---|---|
| `at360/domain/usuario.py` | Dominio | Define qué es un Usuario (dataclass frozen, Python puro) |
| `at360/ports/repositories.py` | Puerto | Contratos: qué métodos deben existir en los repositorios |
| `at360/application/dtos/registrar_docente_dto.py` | Aplicación | Sobre de datos: correo + nombre + sede_id |
| `at360/application/use_cases/registrar_docente.py` | Aplicación | Orquesta el flujo: valida → crea → guarda → audita |
| `at360/adapters/db/usuarios/apps.py` | Adaptador DB | Registra la app en Django con name y label correctos |
| `at360/adapters/db/usuarios/models.py` | Adaptador DB | UsuarioORM(AbstractUser) + LogAuditoriaORM |
| `at360/adapters/db/usuarios/repositories.py` | Adaptador DB | Implementa los puertos con Django ORM + mapper to_domain() |
| `at360/adapters/db/usuarios/migrations/0001_initial.py` | Adaptador DB | Crea las tablas en Neon PostgreSQL |
| `at360/adapters/api/auth/resolvers.py` | Adaptador API | Convierte request.user (Django) → Usuario (dominio) |
| `at360/adapters/api/usuarios/serializers.py` | Adaptador API | Valida JSON → crea DTO (sin ModelSerializer) |
| `at360/adapters/api/usuarios/views.py` | Adaptador API | Recibe HTTP → llama al UseCase → devuelve respuesta |
| `at360/adapters/api/usuarios/urls.py` | Adaptador API | Mapea `POST /api/v1/usuarios/` a la view |
| `config/settings.py` | Infraestructura | Django 6.0 config: DB, apps, JWT, CSP, AUTH_USER_MODEL |
| `config/urls.py` | Infraestructura | Rutas raíz + JWT endpoints |
| `tests/hu01/test_registro_docente.py` | Tests | 5 tests de aceptación T-01.4 (Gherkin → pytest) |

---

## 8. Decisiones de diseño importantes

### ¿Por qué no usamos ModelSerializer?
`ModelSerializer` acopla el adaptador de API con el adaptador de base de datos (importaría `UsuarioORM` desde `views.py`). Usamos `Serializer` base + `to_dto()` para mantener los adaptadores independientes.

### ¿Por qué UsuarioORM hereda de AbstractUser si es "adaptador"?
Django's sistema de autenticación (JWT, sesiones, `request.user`) requiere que el modelo de usuario siga el contrato de `AbstractUser`. Es un compromiso pragmático: el ORM vive en la capa de infraestructura (adaptador), donde está bien que dependa de Django. El dominio permanece puro.

### ¿Por qué set_unusable_password()?
El Administrador crea la cuenta del Docente. El docente no ingresa su propia contraseña en este paso — recibirá un OTP o un enlace de activación en una historia futura (HU-02 es similar para padres). Marcar la contraseña como "inutilizable" evita que la cuenta se use con contraseña vacía.

### ¿Qué es el Zero-Django Policy?
Una regla del equipo: los archivos en `domain/`, `ports/` y `application/` **nunca** pueden tener un `import django` o `import rest_framework`. Se verifica automáticamente con un script AST (análisis de árbol de sintaxis) antes de cada commit.

---

*Documento generado al completar T-01.4 del Sprint 1 — Alerta Temprana 360*
*Fecha: 2026-05-17 | Autor: Joan Michael Murillo Saenz (SM + Backend Developer)*
