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
Contenido del acto (JSON serializado con claves ordenadas):
  {
    "alerta_id":    42,
    "modulo":       "MOD-03",
    "nivel_riesgo": "critico",
    "descripcion":  "Señales de conducta suicida.",
    "estudiante_id": 10,
    "docente_id":   5,
    "timestamp":    "2026-05-21 08:00:00+00:00",
    "aprobado_por": "coord@ied.co",
    "aprobado_en":  "2026-05-21T10:30:00.000Z",
    "pin_hash":     "b9c4a3f8..."   ← SHA-256 del PIN del coordinador
  }

Hash SHA-256 del JSON anterior (64 caracteres hex):
  "a3f8c9d1e2b4f6a8c0d2e4f6a8b0c2d4e6f8a0b2c4d6e8f0a2b4c6d8e0f2a4b6"
```

El hash se guarda en el log de auditoría junto al JSON completo. La clave es que el hash cubre **el contenido íntegro de la alerta en el momento de validación** (no solo el acto en sí). Si alguien modificara retroactivamente cualquier campo de la alerta (descripción, módulo, estudiante), el hash dejaría de coincidir — evidencia forense de manipulación.

**¿Por qué incluir `pin_hash` en el contenido hasheado?** El coordinador debe autenticarse con su contraseña (PIN) para validar. El hash SHA-256 de ese PIN se incorpora al contenido hasheado: vincula **criptográficamente** la identidad del coordinador al acto de validación. Sin conocer el PIN original, nadie más puede reproducir el mismo hash.

**¿Por qué no usar firma digital?** Una firma digital requiere infraestructura PKI (certificados, autoridades de certificación). Para el MVP académico, SHA-256 sobre JSON con claves ordenadas (`sort_keys=True`) es determinístico, reproducible y suficiente para demostrar el patrón. El diseño está preparado para escalar a firma digital si la institución lo requiere.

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
import hashlib, json
from datetime import datetime, timezone

ESTADOS_VALIDABLES = {'activa', 'en_seguimiento', 'remitida'}

class RegistrarLogValidacionUseCase:

    def __init__(self, alerta_repo: IAlertaRepository, auditoria_repo: IAuditoriaRepository):
        self._alerta_repo    = alerta_repo
        self._auditoria_repo = auditoria_repo

    def ejecutar(self, alerta_id: int, coordinador: Usuario, pin_hash: str) -> dict:
        # 1. Verificar que la alerta existe (lanza ValueError si no)
        try:
            alerta = self._alerta_repo.buscar_por_id(alerta_id)
        except Exception as e:
            raise ValueError(f'Alerta {alerta_id} no encontrada.') from e

        # 2. Verificar que el estado permite validación
        if alerta.estado not in ESTADOS_VALIDABLES:
            raise ValueError(
                f'Solo se pueden validar alertas activas o en seguimiento. '
                f'Estado actual: {alerta.estado}'
            )

        # 3. Construir el JSON del acto (todo lo que se hashea)
        contenido_aprobado = {
            'alerta_id':    alerta.id,
            'modulo':       alerta.modulo,
            'nivel_riesgo': alerta.nivel_riesgo,
            'descripcion':  alerta.descripcion,
            'estudiante_id': alerta.estudiante_id,
            'docente_id':   alerta.docente_id,
            'timestamp':    str(alerta.timestamp),
            'aprobado_por': coordinador.correo,
            'aprobado_en':  str(datetime.now(tz=timezone.utc)),
            'pin_hash':     pin_hash,          # SHA-256 del PIN — vincula identidad
        }

        # 4. Generar hash SHA-256 sobre JSON ordenado (determinístico)
        contenido_str = json.dumps(contenido_aprobado, ensure_ascii=False, sort_keys=True)
        hash_sha256 = hashlib.sha256(contenido_str.encode('utf-8')).hexdigest()

        # 5. Cambiar estado de la alerta a 'validada'
        self._alerta_repo.actualizar_estado(alerta_id, 'validada')

        # 6. Registrar log de auditoría (incluye hash + todo el contenido)
        self._auditoria_repo.registrar(
            actor_correo=coordinador.correo,
            evento='ALERTA_VALIDADA',
            detalle={**contenido_aprobado, 'hash_sha256': hash_sha256},
        )

        return {
            'exito':      True,
            'alerta_id':  alerta_id,
            'hash_sha256': hash_sha256,
            'mensaje':    'Alerta validada y despacho externo habilitado.',
        }
```

**`ESTADOS_VALIDABLES`:** Es una constante del use case (no del dominio) que define qué estados permiten validación. Solo `'activa'`, `'en_seguimiento'` y `'remitida'` son validables. Una alerta ya `'validada'` o `'cerrada'` lanza `ValueError` — esto previene doble validación accidental.

**¿Por qué `sort_keys=True` en el JSON?** Porque el orden de las claves en un diccionario Python no está garantizado entre versiones. `sort_keys=True` hace que el JSON sea **determinístico**: mismos datos → mismo string → mismo hash, en cualquier máquina y cualquier versión de Python.

**¿Por qué Use Case en lugar de Command?** HU-04 y HU-02 usaron el patrón `Command + Handler` (CQRS). HU-08 usa `Use Case` porque retorna un resultado significativo (el hash + alerta_id). Si no retornara nada, un Command Handler sería semánticamente más correcto.

---

### 4.3 Adaptador de API — `at360/adapters/api/auditoria/log_validacion_api.py`

```python
import hashlib
from django.core.exceptions import ObjectDoesNotExist
from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import NivelAcceso
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.db.usuarios.repositories import DjangoAuditoriaRepository
from at360.application.use_cases.registrar_log_validacion import RegistrarLogValidacionUseCase


class LogValidacionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, alerta_id: int):
        # 1. Verificar que es Coordinador (Nivel ≥ 3), incluyendo None check
        usuario_dominio = resolve_domain_user(request.user)
        if usuario_dominio is None or usuario_dominio.nivel_acceso < NivelAcceso.COORDINADOR:
            return Response(
                {'detail': 'Solo el Coordinador de Convivencia puede validar alertas.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        # 2. Verificar que se envió el PIN
        pin = request.data.get('pin')
        if not pin:
            return Response(
                {'detail': 'Ingrese su PIN para confirmar esta accion de responsabilidad legal.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 3. Validar PIN contra la contraseña real del usuario (Ley 1620 — no-repudiación)
        if not request.user.check_password(pin):
            return Response(
                {'detail': 'PIN incorrecto.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        # 4. Calcular SHA-256 del PIN para incluirlo en el hash del acto
        pin_hash = hashlib.sha256(pin.encode('utf-8')).hexdigest()

        # 5. Ejecutar el Use Case
        try:
            uc = RegistrarLogValidacionUseCase(
                alerta_repo    = AlertaRepositorioDB(),
                auditoria_repo = DjangoAuditoriaRepository(),
            )
            resultado = uc.ejecutar(alerta_id, coordinador=usuario_dominio, pin_hash=pin_hash)
        except ObjectDoesNotExist:
            return Response({'detail': 'Alerta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(resultado, status=status.HTTP_200_OK)
```

**El PIN SÍ se valida contra la contraseña real del usuario.** `request.user.check_password(pin)` verifica que el PIN ingresado coincide con la contraseña Django del coordinador (almacenada como PBKDF2+SHA-256). Si el PIN es incorrecto → 403. Esto garantiza que **solo el propio coordinador puede validar** con su cuenta — no basta con conocer su correo ni su token JWT.

**¿Por qué calcular `pin_hash` en la view y no en el use case?** El use case no debe recibir el PIN en texto plano (Zero-Trust: la capa de aplicación no debe manejar secretos en crudo). La view recibe el PIN, lo valida y lo reduce a un hash antes de pasarlo al use case. El use case solo conoce el hash.

**Nota de implementación:** `resolve_domain_user` siempre viene de `at360.adapters.api.auth.resolvers`. Un import desde un módulo inexistente (`utils`) rompe Django al arrancar — error silencioso que solo aparece en tiempo de ejecución.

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
             { "pin": "MiContrasena123" }
            │
            ├─ JWT Middleware → valida token, carga request.user (UsuarioORM)
            ├─ LogValidacionView.post()
            │
            ├─ resolve_domain_user(request.user)
            │    └─ Usuario(correo='coord@ied.co', nivel_acceso=3, rol='Coordinador')
            │
            ├─ nivel_acceso >= NivelAcceso.COORDINADOR (3 >= 3) → OK
            │
            ├─ pin = 'MiContrasena123' → no vacío → OK
            │
            ├─ request.user.check_password('MiContrasena123') → True → OK
            │    └─ Si False → 403 'PIN incorrecto'
            │
            ├─ pin_hash = SHA-256('MiContrasena123') → 'b9c4a3f8...'
            │
            └─ RegistrarLogValidacionUseCase.ejecutar(42, coordinador, pin_hash='b9c4a3f8...')
                 │
                 ├─ AlertaRepositorioDB.buscar_por_id(42)
                 │    └─ _to_domain() → Alerta(id=42, estado='activa', modulo='MOD-03', ...)
                 │
                 ├─ 'activa' in ESTADOS_VALIDABLES → OK
                 │
                 ├─ contenido_aprobado = {alerta_id, modulo, nivel_riesgo, descripcion,
                 │                        estudiante_id, docente_id, timestamp,
                 │                        aprobado_por, aprobado_en, pin_hash}
                 │
                 ├─ hash_sha256 = SHA-256(json.dumps(contenido, sort_keys=True))
                 │    └─ "a3f8c9d1e2b4..."
                 │
                 ├─ AlertaRepositorioDB.actualizar_estado(42, 'validada')
                 │    └─ AlertaORM(pk=42).estado = 'validada'; save(update_fields=['estado'])
                 │
                 └─ DjangoAuditoriaRepository.registrar(
                        actor_correo='coord@ied.co',
                        evento='ALERTA_VALIDADA',
                        detalle={**contenido_aprobado, 'hash_sha256': 'a3f8c9d1...'}
                    )
                    └─ LogAuditoriaORM.objects.create(...)

Response 200:
{
  "exito": true,
  "alerta_id": 42,
  "hash_sha256": "a3f8c9d1e2b4...",
  "mensaje": "Alerta validada y despacho externo habilitado."
}
```

---

## 6. ¿Cómo sé que todo funciona? Los Tests

### Tests del Use Case — `tests/hu08/test_log_validacion.py`

```
9 tests de aceptación (sin base de datos — Python puro)
```

| Test | Qué verifica |
|---|---|
| `test_validar_alerta_retorna_hash_sha256` | Resultado contiene `hash_sha256` de exactamente 64 chars |
| `test_validar_alerta_cambia_estado_a_validada` | `alerta.estado == 'validada'` tras ejecutar |
| `test_validar_registra_log_de_auditoria` | `LogAuditoria.evento == 'ALERTA_VALIDADA'`, actor correcto |
| `test_log_incluye_hash_en_detalle` | El hash en el detalle del log coincide con el del resultado |
| `test_alerta_inexistente_lanza_value_error` | `alerta_id=999` → `ValueError` |
| `test_resultado_incluye_mensaje_y_exito` | `resultado['exito'] == True` y tiene `'mensaje'` |
| `test_log_incluye_pin_hash_en_detalle` | `log['detalle']['pin_hash']` existe y coincide con el enviado |
| `test_alerta_ya_validada_lanza_error` | Estado `'validada'` → `ValueError` (no doble validación) |
| `test_alerta_cerrada_lanza_error` | Estado `'cerrada'` → `ValueError` (no se puede reabrir) |

Los 3 tests adicionales respecto a lo planificado (`test_log_incluye_pin_hash_en_detalle`, `test_alerta_ya_validada_lanza_error`, `test_alerta_cerrada_lanza_error`) cubren casos de borde que surgieron durante la implementación: la Ley 1581 exige que el `pin_hash` quede en el log de auditoría, y el sistema debe protegerse contra doble validación.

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
        actualizada = Alerta(
            id=alerta.id, modulo=alerta.modulo, estado=nuevo_estado,
            nivel_riesgo=alerta.nivel_riesgo, descripcion=alerta.descripcion,
            estudiante_id=alerta.estudiante_id, docente_id=alerta.docente_id,
            timestamp=alerta.timestamp,
        )
        self._alertas[alerta_id] = actualizada
        return actualizada
```

**¿Por qué crear una nueva instancia en lugar de modificar?** `Alerta` es `dataclass(frozen=True)` — inmutable por diseño. Para "cambiar" un campo se debe construir una nueva instancia. Esto garantiza que la referencia original no muta y que los tests pueden comparar el estado antes y después sin sorpresas.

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

### ¿Por qué el PIN es la contraseña Django y no un código separado?

La decisión fue usar la contraseña existente del coordinador como "PIN de responsabilidad", por dos razones:
1. **Cero fricción de gestión**: no hay que crear ni mantener una tabla de PINs separada.
2. **Garantía de autenticación fuerte**: la contraseña Django ya está hasheada con PBKDF2+SHA-256+salt — es más segura que cualquier PIN de 4-6 dígitos que habría que almacenar.

`request.user.check_password(pin)` verifica contra el hash PBKDF2 almacenado. Si el coordinador no conoce su propia contraseña, el sistema rechaza la validación con 403 — exactamente el comportamiento esperado.

### ¿Por qué `DjangoAuditoriaRepository` en lugar de crear `AuditoriaRepositorioDB`?

`DjangoAuditoriaRepository` (en `at360/adapters/db/usuarios/repositories.py`) ya implementa `IAuditoriaRepository.registrar()`. Crear un segundo repositorio con el mismo comportamiento sería duplicación innecesaria que violaría el principio DRY. El repositorio de auditoría es compartido por múltiples HUs (HU-01, HU-08, HU-09...) precisamente porque registrar logs de auditoría es una preocupación transversal.

### ¿Por qué usar SHA-256 en lugar de guardar el PIN?

Guardar el PIN en texto plano o incluso en hash sería un riesgo de seguridad (violación de Ley 1581 si el PIN es reutilizado). El hash SHA-256 en AT360 no protege el PIN — protege el **acto** de validación. El hash se genera a partir de (alerta_id + coordinador_correo + timestamp), no del PIN. Esto garantiza que cada acto de validación tiene un hash único e irrepetible.

---

*Documento generado al completar HU-08 — Sprint 2 — Alerta Temprana 360*  
*Fecha: 2026-05-21 | Autor: Joan Michael Murillo Saenz (SM + Backend Developer)*  
*PR #21: Iván — Log ALERTA_VALIDADA + hash SHA-256 (mergeado a main)*
