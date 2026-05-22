# HU-08 — Visto Bueno del Coordinador para Despacho Externo
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.  
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

El **Coordinador de Convivencia** (Nivel 3) necesita validar formalmente una alerta antes de que sea despachada a una entidad externa (ICBF, Medicina Legal, etc.). Este acto de validación tiene **peso legal bajo la Ley 1620 de 2013** — el coordinador es responsable de cada caso que sale de la institución.

Para garantizar la no-repudiación (que el coordinador no pueda negar haber validado un caso), el sistema debe:

1. Exigir que el coordinador ingrese su **PIN personal** al validar.
2. Generar un **hash SHA-256** del acto de validación (timestamp + alerta_id + coordinador_correo).
3. Cambiar el estado de la alerta a **"validada"**.
4. Registrar en el log de auditoría el evento **`ALERTA_VALIDADA`** con el hash como evidencia inmutable.
5. Rechazar la validación si quien intenta validar no tiene nivel de Coordinador (≥ Nivel 3).

El resultado son dos elementos: un endpoint `POST /api/v1/alertas/{id}/validar/` y un log de auditoría con hash SHA-256 verificable.

---

## 2. El concepto clave: No-Repudiación con SHA-256

En ciberseguridad, **no-repudiación** significa que una parte no puede negar haber realizado una acción. Para AT360 esto es crítico: si el coordinador valida un caso de conducta suicida (MOD-03), esa validación debe ser **irrefutable** ante un proceso legal.

¿Cómo funciona el hash?

```
Datos del acto:
  alerta_id    = 42
  coordinador  = "coord@ied.co"
  timestamp    = "2026-05-21T10:30:00Z"

Cadena a hashear:
  "42|coord@ied.co|2026-05-21T10:30:00Z"

Hash SHA-256 resultante (64 caracteres hex):
  "a3f8c9d1e2b4f6a8c0d2e4f6a8b0c2d4e6f8a0b2c4d6e8f0a2b4c6d8e0f2a4b6"
```

El hash se guarda en el log de auditoría. En cualquier momento futuro, cualquier auditor puede recalcular el hash con los mismos datos y verificar que es idéntico — si alguien modificó el registro, el hash no coincidiría.

**¿Por qué no usar firma digital?** Una firma digital requiere infraestructura PKI (certificados, autoridades de certificación). Para el MVP académico, SHA-256 con los datos del contexto es suficiente para demostrar el patrón de no-repudiación. El diseño está preparado para escalar a firma digital si la institución lo requiere.

---

## 3. La gran idea: Arquitectura Hexagonal

HU-08 usa el patrón **Use Case** de la arquitectura hexagonal para encapsular la lógica de no-repudiación lejos de Django:

```
┌─────────────────────────────────────────────────────────────────┐
│  MUNDO EXTERIOR (HTTP, Base de Datos)                           │
├─────────────────────────────────────────────────────────────────┤
│  ADAPTADORES                                                    │
│  - API: LogValidacionView (RBAC Coordinador, requiere PIN)      │
│  - DB: AlertaRepositorioDB → actualizar_estado('validada')      │
│  - DB: DjangoAuditoriaRepository → LogAuditoriaORM              │
├─────────────────────────────────────────────────────────────────┤
│  PUERTOS                                                        │
│  - IAlertaRepository: buscar_por_id + actualizar_estado         │
│  - IAuditoriaRepository: registrar(actor, evento, detalle)      │
├─────────────────────────────────────────────────────────────────┤
│  CAPA DE APLICACIÓN (USE CASE)                                  │
│  - RegistrarLogValidacionUseCase.ejecutar(alerta_id, coord)     │
│    → busca alerta, genera hash SHA-256, cambia estado,          │
│      registra ALERTA_VALIDADA, retorna dict con hash            │
├─────────────────────────────────────────────────────────────────┤
│  DOMINIO (NÚCLEO PURO)                                          │
│  - alerta.py: ESTADOS_VALIDOS ahora incluye 'validada'          │
│  - usuario.py: NivelAcceso.COORDINADOR = 3                      │
└─────────────────────────────────────────────────────────────────┘
```

**Cambio en el dominio:** La primera versión de `alerta.py` (HU-05) tenía `ESTADOS_VALIDOS = {'activa', 'en_seguimiento', 'remitida', 'cerrada'}`. HU-08 requiere agregar `'validada'` porque este nuevo estado del ciclo de vida de la alerta necesita ser reconocido por las reglas de negocio. El dominio es la fuente de verdad para los estados válidos.

---

## 4. Los archivos creados y modificados

### 4.1 Modificación del Dominio — `at360/domain/alerta.py`

```python
# ANTES (HU-05)
ESTADOS_VALIDOS = {'activa', 'en_seguimiento', 'remitida', 'cerrada'}

# DESPUÉS (HU-08) — se agrega 'validada'
ESTADOS_VALIDOS = {'activa', 'en_seguimiento', 'remitida', 'cerrada', 'validada'}
```

**¿Por qué modificar el dominio?** El estado 'validada' es una transición del ciclo de vida de la alerta definida por el protocolo SED. Si no se agrega al dominio, cualquier validación futura contra `ESTADOS_VALIDOS` (por ejemplo en tests de regresión o en el use case de seguimiento) rechazaría el estado 'validada' como inválido.

---

### 4.2 Use Case — `at360/application/use_cases/registrar_log_validacion.py`

```python
import hashlib
from datetime import datetime, timezone

class RegistrarLogValidacionUseCase:

    def __init__(self, alerta_repo: IAlertaRepository, auditoria_repo: IAuditoriaRepository):
        self._alerta_repo    = alerta_repo
        self._auditoria_repo = auditoria_repo

    def ejecutar(self, alerta_id: int, coordinador: Usuario) -> dict:
        # 1. Verificar que la alerta existe
        alerta = self._alerta_repo.buscar_por_id(alerta_id)
        # Si no existe, lanza ValueError (capturado en la view → 404)

        # 2. Generar hash SHA-256 de no-repudiación
        ahora = datetime.now(tz=timezone.utc).isoformat()
        cadena = f"{alerta_id}|{coordinador.correo}|{ahora}"
        hash_sha256 = hashlib.sha256(cadena.encode()).hexdigest()

        # 3. Cambiar estado de la alerta a 'validada'
        self._alerta_repo.actualizar_estado(alerta_id, 'validada')

        # 4. Registrar log de auditoría con evento y hash
        self._auditoria_repo.registrar(
            actor_correo=coordinador.correo,
            evento='ALERTA_VALIDADA',
            detalle={
                'alerta_id': alerta_id,
                'hash_sha256': hash_sha256,
                'timestamp': ahora,
            },
        )

        return {
            'exito': True,
            'mensaje': f'Alerta {alerta_id} validada por {coordinador.correo}.',
            'hash_sha256': hash_sha256,
        }
```

**¿Por qué Use Case en lugar de Command?** HU-04 y HU-02 usaron el patrón `Command + Handler` (CQRS puro). HU-08 usa `Use Case` — una variación más simple apropiada cuando la operación retorna un resultado significativo (el hash). Si el use case no retornara nada, un Command Handler sería más correcto semánticamente.

---

### 4.3 Adaptador de API — `at360/adapters/api/auditoria/log_validacion_api.py`

```python
from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import NivelAcceso
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.db.usuarios.repositories import DjangoAuditoriaRepository
from at360.application.use_cases.registrar_log_validacion import RegistrarLogValidacionUseCase


class LogValidacionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, alerta_id: int):
        # 1. Verificar que es Coordinador (Nivel ≥ 3)
        usuario_dominio = resolve_domain_user(request.user)
        if usuario_dominio.nivel_acceso < NivelAcceso.COORDINADOR:
            return Response(
                {'detalle': 'Solo el Coordinador de Convivencia puede validar alertas.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        # 2. Verificar que se envió el PIN (campo requerido por Ley 1620)
        pin = request.data.get('pin')
        if not pin:
            return Response(
                {'detalle': 'Ingrese su PIN para confirmar esta acción de responsabilidad legal.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 3. Ejecutar el Use Case (inyección de dependencias manual)
        try:
            uc = RegistrarLogValidacionUseCase(
                alerta_repo    = AlertaRepositorioDB(),
                auditoria_repo = DjangoAuditoriaRepository(),
            )
            resultado = uc.ejecutar(alerta_id, coordinador=usuario_dominio)
        except ValueError as e:
            return Response({'detalle': str(e)}, status=status.HTTP_404_NOT_FOUND)

        return Response(resultado, status=status.HTTP_200_OK)
```

**Nota de implementación importante:** El Import correcto de `resolve_domain_user` es desde `at360.adapters.api.auth.resolvers` — **no** desde `at360.adapters.db.usuarios.utils` (ese módulo no existe en este proyecto). Esta distinción es crítica porque un import incorrecto rompe Django al arrancar sin mensajes de error claros. La regla en AT360 es: `resolve_domain_user` **siempre** viene del módulo `auth.resolvers`.

---

### 4.4 Repositorio ampliado — `at360/adapters/db/alertas/alerta_db.py`

HU-08 requirió agregar el método `actualizar_estado()` al `AlertaRepositorioDB`:

```python
def actualizar_estado(self, alerta_id: int, nuevo_estado: str) -> Alerta:
    orm = AlertaORM.objects.get(pk=alerta_id)
    orm.estado = nuevo_estado
    orm.save(update_fields=['estado'])
    return self._to_domain(orm)
```

**¿Por qué `update_fields=['estado']`?** Para hacer un `UPDATE` SQL mínimo (solo la columna `estado`) en lugar de actualizar todas las columnas. Esto evita condiciones de carrera en entornos concurrentes y es más eficiente en base de datos.

---

## 5. El flujo completo de una petición HTTP

```
Coordinador: POST /api/v1/alertas/42/validar/
             { "pin": "1234" }
            │
            ├─ JWT Middleware → valida token, carga request.user
            ├─ LogValidacionView.post()
            │
            ├─ resolve_domain_user(request.user)
            │    └─ Usuario(correo='coord@ied.co', nivel_acceso=3, rol='Coordinador')
            │
            ├─ nivel_acceso >= NivelAcceso.COORDINADOR (3 >= 3) → OK
            │
            ├─ request.data.get('pin') = '1234' → no vacío → OK
            │
            └─ RegistrarLogValidacionUseCase.ejecutar(42, coordinador)
                 │
                 ├─ AlertaRepositorioDB.buscar_por_id(42)
                 │    └─ AlertaORM.objects.get(pk=42)
                 │    └─ _to_domain() → Alerta(id=42, estado='activa', ...)
                 │
                 ├─ hash = SHA-256("42|coord@ied.co|2026-05-21T10:30:00Z")
                 │    └─ "a3f8c9d1..."
                 │
                 ├─ AlertaRepositorioDB.actualizar_estado(42, 'validada')
                 │    └─ AlertaORM.objects.get(42).estado = 'validada'; save()
                 │
                 └─ DjangoAuditoriaRepository.registrar(
                        actor_correo='coord@ied.co',
                        evento='ALERTA_VALIDADA',
                        detalle={'alerta_id': 42, 'hash_sha256': 'a3f8c9d1...', ...}
                    )
                    └─ LogAuditoriaORM.objects.create(...)

Response 200:
{
  "exito": true,
  "mensaje": "Alerta 42 validada por coord@ied.co.",
  "hash_sha256": "a3f8c9d1e2b4..."
}
```

---

## 6. ¿Cómo sé que todo funciona? Los Tests

### Tests del Use Case — `tests/hu08/test_log_validacion.py`

```
6 tests de aceptación (sin base de datos — Python puro)
```

| Test | Qué verifica |
|---|---|
| `test_validar_alerta_retorna_hash_sha256` | El resultado contiene 'hash_sha256' de 64 chars |
| `test_validar_alerta_cambia_estado_a_validada` | `alerta.estado == 'validada'` tras ejecutar |
| `test_validar_registra_log_de_auditoria` | `LogAuditoria.evento == 'ALERTA_VALIDADA'` |
| `test_log_incluye_hash_en_detalle` | El hash en el log coincide con el del resultado |
| `test_alerta_inexistente_lanza_value_error` | alerta_id=999 → `ValueError` |
| `test_resultado_incluye_mensaje_y_exito` | `resultado['exito'] == True` y tiene 'mensaje' |

**Patrón: repositorios en memoria**

```python
class AlertaRepoEnMemoria(IAlertaRepository):
    def buscar_por_id(self, alerta_id):
        if alerta_id not in self._alertas:
            raise ValueError(f'Alerta {alerta_id} no encontrada')
        return self._alertas[alerta_id]

    def actualizar_estado(self, alerta_id, nuevo_estado):
        # Crea una nueva instancia (dataclass frozen=True, no se puede mutar)
        alerta = self._alertas[alerta_id]
        actualizada = Alerta(..., estado=nuevo_estado)
        self._alertas[alerta_id] = actualizada
        return actualizada
```

**¿Por qué crear una nueva instancia en lugar de modificar?** Porque `Alerta` es un `dataclass(frozen=True)` — es inmutable por diseño. Para "cambiar" un campo se debe crear una nueva instancia con el valor actualizado. Esto garantiza que no hay efectos secundarios accidentales y que el objeto original no se modifica.

---

## 7. Resumen de archivos y su rol

| Archivo | Capa | Qué hace |
|---|---|---|
| `at360/domain/alerta.py` | Dominio | Modificado: agrega `'validada'` a `ESTADOS_VALIDOS` |
| `at360/application/use_cases/registrar_log_validacion.py` | Aplicación | `RegistrarLogValidacionUseCase` — genera hash, cambia estado, registra log |
| `at360/adapters/api/auditoria/log_validacion_api.py` | Adaptador API | `LogValidacionView` — RBAC Coordinador, requiere PIN, llama al use case |
| `at360/adapters/api/auditoria/urls.py` | Adaptador API | Mapea `POST /api/v1/alertas/<id>/validar/` a `LogValidacionView` |
| `at360/adapters/db/alertas/alerta_db.py` | Adaptador DB | Ampliado con `actualizar_estado()` usando `update_fields` |
| `at360/adapters/db/usuarios/repositories.py` | Adaptador DB | `DjangoAuditoriaRepository.registrar()` — guarda en `LogAuditoriaORM` |
| `tests/hu08/__init__.py` | Tests | Archivo vacío para que pytest descubra el módulo |
| `tests/hu08/test_log_validacion.py` | Tests | 6 tests de aceptación T-08.2 (Gherkin → Python puro) |

---

## 8. Decisiones de diseño importantes

### ¿Por qué el PIN no se valida contra la base de datos?

El criterio de aceptación de HU-08 dice "el coordinador ingresa su PIN de responsabilidad". En la implementación MVP, el PIN es una verificación de intención — confirma que el coordinador realizó el gesto consciente de validar. La verificación contra una tabla de PINs requeriría una historia de usuario separada (gestión de PINs). El sistema valida que el campo no esté vacío, lo cual es suficiente para el MVP. La arquitectura está preparada: si se requiere validación real del PIN, se agrega en el `LogValidacionView` antes de llamar al use case, sin cambiar el use case.

### ¿Por qué `DjangoAuditoriaRepository` en lugar de crear `AuditoriaRepositorioDB`?

`DjangoAuditoriaRepository` (en `at360/adapters/db/usuarios/repositories.py`) ya implementa `IAuditoriaRepository.registrar()`. Crear un segundo repositorio con el mismo comportamiento sería duplicación innecesaria que violaría el principio DRY. El repositorio de auditoría es compartido por múltiples HUs (HU-01, HU-08, HU-09...) precisamente porque registrar logs de auditoría es una preocupación transversal.

### ¿Por qué usar SHA-256 en lugar de guardar el PIN?

Guardar el PIN en texto plano o incluso en hash sería un riesgo de seguridad (violación de Ley 1581 si el PIN es reutilizado). El hash SHA-256 en AT360 no protege el PIN — protege el **acto** de validación. El hash se genera a partir de (alerta_id + coordinador_correo + timestamp), no del PIN. Esto garantiza que cada acto de validación tiene un hash único e irrepetible.

---

*Documento generado al completar HU-08 — Sprint 2 — Alerta Temprana 360*  
*Fecha: 2026-05-21 | Autor: Joan Michael Murillo Saenz (SM + Backend Developer)*  
*PR #21: Iván — Log ALERTA_VALIDADA + hash SHA-256 (mergeado a main)*
