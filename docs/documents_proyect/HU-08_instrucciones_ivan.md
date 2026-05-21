# HU-08 — Instrucciones de corrección para PR #21
## Lo que hay que arreglar antes de hacer merge

> **Para Ivan.** Tu PR tiene 3 bugs que rompen el sistema y no tiene tests.
> Sigue este documento paso a paso. Cada sección tiene el archivo exacto, qué borrar y qué poner.

---

## Bug #1 — Import incorrecto (rompe Django al arrancar)

**Archivo:** `at360/adapters/api/auditoria/log_validacion_api.py`

**Línea 6 — QUITAR esto:**
```python
from at360.adapters.db.usuarios.utils import resolve_domain_user
```

**PONER esto en su lugar:**
```python
from at360.adapters.api.auth.resolvers import resolve_domain_user
```

El módulo `utils` no existe. En este proyecto `resolve_domain_user` siempre viene de `at360.adapters.api.auth.resolvers`. Es el mismo error que tenías en HU-12 con `carga_masiva_api.py`.

---

## Bug #2 — Estado 'validada' no existe en el dominio

**Archivo:** `at360/domain/alerta.py`

**Línea 6 — QUITAR esto:**
```python
ESTADOS_VALIDOS = {'activa', 'en_seguimiento', 'remitida', 'cerrada'}
```

**PONER esto en su lugar:**
```python
ESTADOS_VALIDOS = {'activa', 'en_seguimiento', 'remitida', 'cerrada', 'validada'}
```

El criterio de aceptación de HU-08 en Taiga dice: *"la alerta cambia a estado 'Validada'"*.
El dominio es la fuente de verdad para los estados válidos. Si no lo agregas aquí, cualquier validación futura contra `ESTADOS_VALIDOS` fallará.

---

## Bug #3 — Duplicación: `auditoria_db.py` es innecesario

Ya existe `DjangoAuditoriaRepository` en `at360/adapters/db/usuarios/repositories.py` (línea 39) que hace exactamente lo mismo que tu nuevo `auditoria_db.py`.

**Paso 3a — BORRAR el archivo:**
```
at360/adapters/db/usuarios/auditoria_db.py
```
(simplemente eliminarlo del PR / del commit)

**Paso 3b — En `log_validacion_api.py`, cambiar el import de la línea 9:**

QUITAR:
```python
from at360.adapters.db.usuarios.auditoria_db import AuditoriaRepositorioDB
```

PONER:
```python
from at360.adapters.db.usuarios.repositories import DjangoAuditoriaRepository
```

**Paso 3c — En `log_validacion_api.py`, línea 38, cambiar la instancia:**

QUITAR:
```python
auditoria_repo = AuditoriaRepositorioDB(),
```

PONER:
```python
auditoria_repo = DjangoAuditoriaRepository(),
```

---

## Cómo quedar el archivo completo `log_validacion_api.py`

Reemplaza el contenido completo del archivo por esto:

```python
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import NivelAcceso
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.db.usuarios.repositories import DjangoAuditoriaRepository
from at360.application.use_cases.registrar_log_validacion import RegistrarLogValidacionUseCase


class LogValidacionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, alerta_id: int):

        usuario_dominio = resolve_domain_user(request.user)
        if usuario_dominio.nivel_acceso < NivelAcceso.COORDINADOR:
            return Response(
                {'detalle': 'Solo el Coordinador de Convivencia puede validar alertas.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        pin = request.data.get('pin')
        if not pin:
            return Response(
                {'detalle': 'Ingrese su PIN para confirmar esta accion de responsabilidad legal.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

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

---

## Lo que falta: los Tests

Crea el archivo `tests/hu08/__init__.py` (vacío) y `tests/hu08/test_log_validacion.py` con este contenido:

```python
"""
Tests de aceptacion HU-08 — Visto Bueno del Coordinador (Log ALERTA_VALIDADA)
"""
import unittest
from datetime import datetime, timezone

from at360.domain.alerta import Alerta
from at360.domain.usuario import Usuario, NivelAcceso, RolUsuario
from at360.ports.repositories import IAlertaRepository, IAuditoriaRepository
from at360.application.use_cases.registrar_log_validacion import RegistrarLogValidacionUseCase


# ---------------------------------------------------------------------------
# Repos en memoria
# ---------------------------------------------------------------------------

class AlertaRepoEnMemoria(IAlertaRepository):

    def __init__(self, alertas=None):
        self._alertas = {a.id: a for a in (alertas or [])}
        self._log_estados = {}

    def guardar(self, alerta): return alerta
    def listar_por_estudiante(self, eid): return []
    def listar_activas_por_criticidad(self): return []

    def buscar_por_id(self, alerta_id):
        if alerta_id not in self._alertas:
            raise ValueError(f'Alerta {alerta_id} no encontrada')
        return self._alertas[alerta_id]

    def actualizar_estado(self, alerta_id, nuevo_estado):
        alerta = self._alertas[alerta_id]
        actualizada = Alerta(
            id=alerta.id, modulo=alerta.modulo, estado=nuevo_estado,
            nivel_riesgo=alerta.nivel_riesgo, descripcion=alerta.descripcion,
            estudiante_id=alerta.estudiante_id, docente_id=alerta.docente_id,
            timestamp=alerta.timestamp,
        )
        self._alertas[alerta_id] = actualizada
        self._log_estados[alerta_id] = nuevo_estado
        return actualizada


class AuditoriaRepoEnMemoria(IAuditoriaRepository):

    def __init__(self):
        self.logs = []

    def registrar(self, actor_correo, evento, detalle):
        self.logs.append({'actor': actor_correo, 'evento': evento, 'detalle': detalle})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _coordinador():
    return Usuario(id=2, correo='coord@ied.co', nombre_completo='Coordinador',
                   rol=RolUsuario.COORDINADOR, sede_id=1, nivel_acceso=NivelAcceso.COORDINADOR)


def _alerta_activa():
    return Alerta(
        id=1, modulo='MOD-01', estado='activa', nivel_riesgo='critico',
        descripcion='Descripcion del incidente',
        estudiante_id=10, docente_id=5,
        timestamp=datetime.now(tz=timezone.utc),
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestRegistrarLogValidacion(unittest.TestCase):

    def _uc(self, alertas=None):
        self.alerta_repo   = AlertaRepoEnMemoria(alertas or [_alerta_activa()])
        self.auditoria_repo = AuditoriaRepoEnMemoria()
        return RegistrarLogValidacionUseCase(
            alerta_repo    = self.alerta_repo,
            auditoria_repo = self.auditoria_repo,
        )

    def test_validar_alerta_retorna_hash_sha256(self):
        resultado = self._uc().ejecutar(1, _coordinador())
        self.assertIn('hash_sha256', resultado)
        self.assertEqual(len(resultado['hash_sha256']), 64)  # SHA-256 = 64 hex chars

    def test_validar_alerta_cambia_estado_a_validada(self):
        uc = self._uc()
        uc.ejecutar(1, _coordinador())
        self.assertEqual(self.alerta_repo._alertas[1].estado, 'validada')

    def test_validar_registra_log_de_auditoria(self):
        uc = self._uc()
        uc.ejecutar(1, _coordinador())
        self.assertEqual(len(self.auditoria_repo.logs), 1)
        log = self.auditoria_repo.logs[0]
        self.assertEqual(log['evento'], 'ALERTA_VALIDADA')
        self.assertEqual(log['actor'], 'coord@ied.co')

    def test_log_incluye_hash_en_detalle(self):
        uc = self._uc()
        resultado = uc.ejecutar(1, _coordinador())
        log = self.auditoria_repo.logs[0]
        self.assertEqual(log['detalle']['hash_sha256'], resultado['hash_sha256'])

    def test_alerta_inexistente_lanza_value_error(self):
        uc = self._uc(alertas=[])
        with self.assertRaises(ValueError):
            uc.ejecutar(999, _coordinador())

    def test_resultado_incluye_mensaje_y_exito(self):
        resultado = self._uc().ejecutar(1, _coordinador())
        self.assertTrue(resultado['exito'])
        self.assertIn('mensaje', resultado)


if __name__ == '__main__':
    unittest.main()
```

---

## Resumen de todos los cambios

| Archivo | Acción | Detalle |
|---|---|---|
| `at360/domain/alerta.py` | Modificar | Agregar `'validada'` a `ESTADOS_VALIDOS` |
| `at360/adapters/api/auditoria/log_validacion_api.py` | Modificar | Corregir import `resolve_domain_user` + usar `DjangoAuditoriaRepository` |
| `at360/adapters/db/usuarios/auditoria_db.py` | **Eliminar** | Ya existe `DjangoAuditoriaRepository` en `repositories.py` |
| `tests/hu08/__init__.py` | Crear | Archivo vacío |
| `tests/hu08/test_log_validacion.py` | Crear | 6 tests de aceptación |

---

## Cómo verificar que funciona

Desde la raíz del proyecto, con el entorno virtual activado:

```bash
python -m pytest tests/hu08/ -v
```

Deben pasar 6 tests. Si alguno falla, revisa que aplicaste los 3 bugs uno por uno.

También verifica que Django arranca sin errores:

```bash
python manage.py check
```
