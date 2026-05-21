# Guia de Arquitectura Hexagonal — Alerta Temprana 360

> Lectura obligatoria antes de crear cualquier archivo `.py` en este proyecto.
> Tiempo estimado: 10 minutos.

---

## La regla de oro: Zero-Django Policy

El dominio del negocio **nunca** importa Django ni REST Framework.

```
# PROHIBIDO en domain/, ports/, application/
from django.db import models          # NO
from django.http import HttpResponse  # NO
from rest_framework import serializers # NO
```

Si escribes eso en esas carpetas, el PR sera rechazado.

---

## Mapa de capas y que va en cada una

```
at360/
├── domain/          <- Logica pura de negocio. Cero dependencias externas.
├── ports/           <- Contratos (ABCs). Solo tipos de dominio.
├── application/     <- Casos de uso y comandos. Solo dominio + puertos.
└── adapters/
    ├── db/          <- ORM de Django, migraciones, repositorios concretos.
    └── api/         <- Views de DRF, serializers, URLs.
```

**Regla de dependencias:** las flechas solo apuntan hacia adentro.

```
adapters  -->  application  -->  ports  -->  domain
```

`domain` no conoce a nadie. `ports` solo conoce a `domain`. `application` usa `ports`. `adapters` implementa `ports` y usa `application`.

---

## Checklist antes de crear un archivo

### En `domain/`

- [ ] Solo `@dataclass(frozen=True)` o enums puros
- [ ] Ningun import de Django, DRF, SQLAlchemy, etc.
- [ ] Sin acceso a BD — ni `.objects`, ni `.save()`, ni `.filter()`
- [ ] Los IDs de relaciones son `int` simples (sin ForeignKey)

**Ejemplo correcto (`domain/vinculo.py`):**
```python
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class TokenOTP:
    id: int | None
    token_hash: str
    estudiante_id: int   # int, NO ForeignKey
    valid_until: datetime
    usado: bool
```

**Ejemplo incorrecto (lo que hizo Ivan con alerta.py):**
```python
# MAL — esto contamina el dominio con Django
from django.db import models

class Alerta(models.Model):   # NUNCA heredes de models.Model en domain/
    estudiante = models.ForeignKey(...)  # NUNCA
```

---

### En `ports/`

- [ ] Solo clases abstractas (`ABC` + `@abstractmethod`)
- [ ] Los tipos de parametros y retorno son del `domain/`, nunca ORM
- [ ] Importa `Alerta`, `TokenOTP`, etc. — nunca `AlertaORM`

**Ejemplo correcto:**
```python
from abc import ABC, abstractmethod
from at360.domain.alerta import Alerta

class IAlertaRepository(ABC):
    @abstractmethod
    def guardar(self, alerta: Alerta) -> Alerta: ...
```

---

### En `application/`

- [ ] El use case recibe repos por constructor (inyeccion de dependencias)
- [ ] Solo trabaja con objetos de `domain/` — nunca con ORM
- [ ] No hace `.objects.get()` ni `.save()` directamente

**Ejemplo correcto:**
```python
class RegistrarAlertaUseCase:
    def __init__(self, repo: IAlertaRepository):  # recibe el contrato
        self._repo = repo

    def ejecutar(self, dto: AlertaDTO, docente: Usuario) -> Alerta:
        alerta = Alerta(id=None, ...)        # crea dominio puro
        return self._repo.guardar(alerta)    # delega persistencia al repo
```

---

### En `adapters/db/<modulo>/`

- [ ] `models.py` contiene el ORM de Django (sufijo `ORM`: `AlertaORM`)
- [ ] `apps.py` define el `AppConfig` con `label` unico
- [ ] `repositories.py` (o `alerta_db.py`) implementa la ABC de `ports/`
- [ ] El repositorio convierte ORM <-> dominio con `_to_domain()`
- [ ] Agregar el app a `INSTALLED_APPS` en `config/settings.py`
- [ ] Crear migracion: `python manage.py makemigrations <label>`

**Estructura minima para un nuevo modulo (ej: HU-09 bitacora):**
```
adapters/db/bitacora/
├── __init__.py
├── apps.py          # BitacoraConfig, label='bitacora'
├── models.py        # IntervencionORM(models.Model)
└── repositories.py  # IntervencionRepositorioDB(IIntervencionRepository)
```

---

### En `adapters/api/<modulo>/`

- [ ] `views.py` — usa `resolve_domain_user(request.user)` para convertir usuario
- [ ] Serializers heredan de `serializers.Serializer` (NO `ModelSerializer`)
- [ ] La view instancia el use case con los repositorios concretos
- [ ] Agregar URL en `config/urls.py`

**Ejemplo correcto:**
```python
class AlertaCreateView(APIView):
    def post(self, request):
        docente = resolve_domain_user(request.user)  # convierte a dominio
        dto = AlertaDTO(...)
        use_case = RegistrarAlertaUseCase(repo=AlertaRepositorioDB())
        alerta = use_case.ejecutar(dto, docente=docente)
        return Response({'id': alerta.id, ...}, status=201)
```

**Ejemplo incorrecto:**
```python
# MAL: accede al ORM directamente desde la view
estudiante = Usuario.objects.get(id=datos['estudiante_id'])  # NUNCA
```

---

## Patron completo de una HU nueva (ejemplo: HU-09)

```
1. domain/intervencion.py          <- dataclass puro
2. ports/repositories.py           <- agregar IIntervencionRepository
3. application/commands/           <- RegistrarIntervencionCommand + Handler
4. adapters/db/bitacora/
   ├── __init__.py
   ├── apps.py
   ├── models.py                   <- IntervencionORM
   └── repositories.py             <- IntervencionRepositorioDB
5. adapters/api/bitacora/
   ├── __init__.py
   ├── serializers.py
   ├── views.py
   └── urls.py
6. config/settings.py              <- agregar 'at360.adapters.db.bitacora'
7. config/urls.py                  <- agregar path('api/v1/bitacora/', ...)
8. python manage.py makemigrations bitacora
9. tests/hu09/
   ├── test_domain_intervencion.py  <- tests puros, sin DB
   └── test_bitacora_api.py        <- tests de aceptacion contra Neon
```

---

## Errores que causaron refactor en esta iteracion (HU-05)

| Archivo | Error | Correccion |
|---|---|---|
| `domain/alerta.py` | `class Alerta(models.Model)` | `@dataclass(frozen=True)` |
| `ports/repositories.py` | Usaba `Alerta` sin importarla | Agregado `from at360.domain.alerta import Alerta` |
| `adapters/db/alertas/alerta_db.py` | `from ...ports.alerta_repository import AlertaRepository` | `from at360.ports.repositories import IAlertaRepository` |
| `adapters/api/alertas/alerta_api.py` | `Usuario.objects.get(id=...)` | `resolve_domain_user(request.user)` |
| `application/signals.py` | `post_save` en dataclass | Eliminado; notificacion va en use case |
| `application/tasks.py` | `Alerta.objects.get(id=...)` | `AlertaORM.objects.get(id=...)` |

---

## Como resolver conflictos de merge al hacer PR

Cuando creas un PR de `feature/HU-XX` hacia `main`, GitHub puede mostrar conflictos si otro compañero toco los mismos archivos en `main`. Aqui el proceso para resolverlos correctamente.

### Regla de oro al resolver conflictos

**Nuestra rama `feature/HU-XX` siempre tiene la version correcta** — sigue la arquitectura hexagonal, tiene tests que pasan, y fue revisada. Si `main` tiene una version vieja (sin serializer, con ORM en el dominio, con acceso directo a `request.data`), **nuestra version gana**.

### Caso real: conflicto en `alerta_api.py` (HU-05 vs main)

GitHub mostro esto al crear el PR de `feature/HU-05`:

```
<<<<<<< feature/HU-05 (Current change)
        serializer = RegistrarAlertaSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        dto = serializer.to_dto()
=======
        datos = request.data

        dto = AlertaDTO(
            modulo=datos['modulo'],
            descripcion=datos['descripcion'],
            estudiante_id=int(datos['estudiante_id']),
        )
>>>>>>> main (Incoming change)
```

**Decision:** Aceptar `Current change` (feature/HU-05). Razon: la version de `main` accede directamente a `request.data` sin validar — esto no maneja campos faltantes, no valida el modulo, y no da mensajes de error claros. La version de la feature usa el serializer correctamente.

### Paso a paso en GitHub web

1. Abre el PR en GitHub — si hay conflictos, aparece el boton **"Resolve conflicts"**.
2. GitHub muestra el archivo con los marcadores `<<<<<<<`, `=======`, `>>>>>>>`.
3. Para cada bloque de conflicto:
   - Lee las dos versiones (Current = tu rama, Incoming = main).
   - Aplica la tabla de decision de abajo.
   - Borra los marcadores y deja solo el codigo correcto.
4. Cuando el archivo este limpio, haz clic en **"Mark as resolved"**.
5. Repite para cada archivo con conflicto.
6. Clic en **"Commit merge"**.

### Tabla de decision rapida

| Situacion | Que hacer |
|---|---|
| `main` usa `request.data['campo']` directamente, tu rama usa serializer | Quedarte con **tu rama** |
| `main` tiene `class X(models.Model)` en `domain/`, tu rama tiene `@dataclass` | Quedarte con **tu rama** |
| `main` tiene `Usuario.objects.get(...)` en la view, tu rama usa `resolve_domain_user` | Quedarte con **tu rama** |
| `main` agrego un campo nuevo al ORM que tu rama no tiene | **Fusionar ambos** — mantener tu logica + agregar el campo nuevo |
| `main` agrego una nueva URL que tu rama no toca | **Aceptar ambas** — quedate con tu URL y agrega la de main tambien |
| No sabes cual es correcta | Preguntale a Michael antes de hacer merge |

### Como evitar conflictos la proxima vez

Antes de crear una rama `feature/HU-XX` nueva:

```bash
# 1. Asegurarte de que main esta actualizado
git checkout main
git pull origin main

# 2. Crear la rama desde main actualizado
git checkout -b feature/HU-09
```

Si tu rama lleva varios dias y main recibio cambios:

```bash
# Actualizar tu rama con los ultimos cambios de main
git fetch origin
git merge origin/main
# Resolver conflictos si los hay, luego continuar
```

---

## Preguntas frecuentes

**P: Quiero hacer un `.filter()` en el use case para buscar datos. ¿Puedo?**
R: No. El use case llama a un metodo del repositorio (ej: `self._repo.buscar_por_estudiante(id)`). El `filter()` va dentro del repositorio en `adapters/db/`.

**P: Necesito mandar un email cuando se guarda una alerta. ¿Django signals?**
R: No. Llama la funcion de notificacion desde el use case despues de `guardar()`. Actualmente es un stub síncrono (`logger.warning`). Cuando se configure un servicio de colas de tareas (futuro Celery si el volumen lo justifica, ver ADR-001), la llamada asíncrona se agregará en ese mismo punto.

**P: El ORM necesita un ForeignKey a otro modelo. ¿Lo pongo en el dataclass del dominio?**
R: No. En el dominio usa `estudiante_id: int`. En el ORM puedes poner un `IntegerField` hasta que el modelo relacionado exista; cuando exista, conviertes a `ForeignKey` solo en el ORM — el dominio no cambia.

**P: ¿Puedo importar desde `adapters/` en `application/`?**
R: No. `application/` solo importa de `domain/` y `ports/`. Los adaptadores concretos se inyectan en runtime desde las views.
