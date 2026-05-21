# HU-10 — Escalamiento Automático de Alerta No Atendida
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.  
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

El **Coordinador de Convivencia** necesita garantizar que ningún caso crítico quede sin respuesta institucional. Cuando un Docente registra una alerta pero no realiza ningún seguimiento en el tiempo máximo permitido, el sistema debe **escalar automáticamente** ese caso.

Los umbrales son:

| Nivel de riesgo | Tiempo máximo sin seguimiento |
|---|---|
| Crítico (MOD-01, MOD-03) | **24 horas** |
| Alto (MOD-02, MOD-04) | **48 horas** |
| Medio (MOD-05, MOD-06) | **72 horas** |

El **contador se reinicia** cada vez que el Docente registra un nuevo seguimiento. Si hay un seguimiento hace 10 horas en una alerta de 50 horas de antigüedad, el sistema no escala (las 10 horas no superan los 24 h del umbral crítico).

El resultado son tres elementos implementados:
- Use case puro `EscalarAlertasUseCase` — lógica de umbrales sin Django
- Management command `check_escalamientos` — ejecutable cada 30 min via cron
- Registro en `LogAuditoriaORM` con evento `ALERTA_ESCALADA` por cada escalamiento

---

## 2. Concepto clave: Management Command + Cron (sin Celery)

El sprint backlog original pedía Celery Beat. Celery no estaba instalado y requiere Redis como broker (infraestructura adicional costosa). La alternativa elegida es más simple y produce el mismo resultado:

```
                ┌─────────────────────────────────────────────┐
                │  Railway Cron Job (*/30 * * * *)            │
                │  python manage.py check_escalamientos       │
                └──────────────────┬──────────────────────────┘
                                   │  cada 30 minutos
                    ┌──────────────▼──────────────┐
                    │  check_escalamientos         │
                    │  (management command)        │
                    └──────┬───────────────────────┘
                           │
              ┌────────────▼────────────┐
              │  1. Lee AlertaORM       │
              │     estado IN           │
              │     (activa,            │
              │      en_seguimiento)    │
              └────────────┬────────────┘
                           │
              ┌────────────▼────────────┐
              │  2. Para cada alerta:   │
              │     ¿tiene seguimiento? │
              │     Sí → usa su fecha   │
              │     No → usa fecha      │
              │           de la alerta  │
              └────────────┬────────────┘
                           │
              ┌────────────▼────────────┐
              │  3. ¿Ya fue escalada?   │
              │     (LogAuditoria con   │
              │     ALERTA_ESCALADA)    │
              │     Sí → skip           │
              └────────────┬────────────┘
                           │
              ┌────────────▼────────────┐
              │  4. EscalarAlertasUseCase│
              │     (lógica de umbrales) │
              │     puro Python         │
              └────────────┬────────────┘
                           │
              ┌────────────▼────────────┐
              │  5. LogAuditoriaORM     │
              │     evento=ALERTA_ESCALADA│
              │     + logger.warning    │
              │     (stub email)        │
              └─────────────────────────┘
```

**¿Por qué no Celery?** Celery requiere Redis como broker (un servicio adicional en Railway), añade complejidad operativa y no está justificado para un contexto académico donde el cron cada 30 min cumple exactamente los mismos criterios de aceptación.

---

## 3. Los archivos creados y su rol

### 3.1 DTO — `at360/application/dtos/escalacion_dto.py`

```python
@dataclass(frozen=True)
class AlertaEscalacionDTO:
    alerta_id:            int
    nivel_riesgo:         str       # 'critico' | 'alto' | 'medio'
    docente_id:           int
    estudiante_id:        int
    referencia_timestamp: datetime  # timestamp alerta o último seguimiento
```

Este objeto de transferencia lleva la información del dominio desde el adaptador (que sabe de ORM) hasta el use case (que no sabe nada de Django).

### 3.2 Use Case — `at360/application/use_cases/escalar_alertas.py`

```python
UMBRALES_HORAS = {'critico': 24, 'alto': 48, 'medio': 72}

class EscalarAlertasUseCase:
    def ejecutar(
        self,
        candidatos: list[AlertaEscalacionDTO],
        ahora: datetime,
    ) -> list[AlertaEscalacionDTO]:
        resultado = []
        for c in candidatos:
            umbral_h = UMBRALES_HORAS.get(c.nivel_riesgo, 72)
            horas = (ahora - c.referencia_timestamp).total_seconds() / 3600
            if horas >= umbral_h:
                resultado.append(c)
        return resultado
```

**Zero-Django Policy:** Este archivo no importa ningún módulo de Django ni de la base de datos. Es Python puro — se puede testear con `SimpleTestCase` (sin conectar a la BD) y se puede reutilizar en cualquier contexto.

### 3.3 Management Command — `at360/adapters/db/alertas/management/commands/check_escalamientos.py`

El management command es el único lugar donde se mezclan ORM y lógica de aplicación, y está correctamente ubicado en la capa de adaptadores.

**Flujo del comando:**

```python
class Command(BaseCommand):
    def handle(self, *args, **options):
        ahora = datetime.now(tz=timezone.utc)

        # 1. IDs de alertas ya escaladas (idempotencia)
        ya_escaladas = {log.detalle.get('alerta_id') for log in
                        LogAuditoriaORM.objects.filter(evento='ALERTA_ESCALADA')}

        # 2. Alertas candidatas (activa + en_seguimiento, no escaladas)
        for alerta in AlertaORM.objects.filter(estado__in=['activa', 'en_seguimiento']):
            if alerta.pk in ya_escaladas:
                continue
            ultimo_seg = SeguimientoORM.objects.filter(alerta_id=alerta.pk)
                                               .order_by('-timestamp').first()
            referencia = ultimo_seg.timestamp if ultimo_seg else alerta.timestamp
            candidatos.append(AlertaEscalacionDTO(..., referencia_timestamp=referencia))

        # 3. Use case determina cuáles escalan
        a_escalar = EscalarAlertasUseCase().ejecutar(candidatos, ahora)

        # 4. Audit log + stub de notificación
        for dto in a_escalar:
            DjangoAuditoriaRepository().registrar(evento='ALERTA_ESCALADA', ...)
            logger.warning('[HU-10] ESCALAMIENTO | alerta_id=%s ...', ...)
```

**Concepto de idempotencia:** Si el comando se ejecuta dos veces (porque el cron corrió dos veces, o porque hubo un reintento), la misma alerta no se escalará dos veces. El `ya_escaladas` set verifica el audit log antes de procesar.

---

## 4. Flujo completo de un escalamiento

### Caso: Alerta crítica (MOD-03) sin seguimiento por 27 horas

```
[Railway Cron] */30 * * * *
  → python manage.py check_escalamientos
          │
          ▼
[Command.handle()]
  ↳ ahora = 2026-05-22T10:00:00Z
          │
          ▼
[AlertaORM.objects.filter(estado__in=['activa', 'en_seguimiento'])]
  → [Alerta#15 (activa, critico), Alerta#16 (en_seguimiento, medio)]
          │
          ▼
[Para Alerta#15]
  ↳ Sin seguimientos → referencia = alerta.timestamp (2026-05-21T07:00:00Z)
  ↳ horas = 27h → supera umbral crítico (24h) ✓
  ↳ No está en ya_escaladas ✓
  → candidatos = [AlertaEscalacionDTO(alerta_id=15, nivel='critico', ref=2026-05-21T07:00Z)]
          │
          ▼
[Para Alerta#16]
  ↳ Tiene seguimiento desde hace 20h → referencia = seguimiento.timestamp
  ↳ horas = 20h → NO supera umbral medio (72h) ✗
  → no se agrega a candidatos
          │
          ▼
[EscalarAlertasUseCase.ejecutar([dto_15], ahora)]
  → [dto_15]  (solo la crítica superó umbral)
          │
          ▼
[DjangoAuditoriaRepository.registrar()]
  ↳ LogAuditoriaORM.objects.create(
        actor_correo='sistema@at360.interno',
        evento='ALERTA_ESCALADA',
        detalle={'alerta_id': 15, 'nivel_riesgo': 'critico',
                 'docente_id': 5, 'estudiante_id': 77}
    )
          │
          ▼
[logger.warning()] → registro en stdout de Railway
  "[HU-10] ESCALAMIENTO | alerta_id=15 | nivel=critico | docente_id=5 | estudiante_id=77"

Salida: "check_escalamientos: 1 candidatas evaluadas, 1 escaladas."
```

### Próxima ejecución (30 min después)

```
[ya_escaladas] = {15}  ← ya tiene LogAuditoriaORM con ALERTA_ESCALADA
→ Alerta#15 se salta
→ "check_escalamientos: 0 candidatas evaluadas, 0 escaladas."
```

La alerta **no vuelve a escalarse** — la idempotencia protege al Coordinador del spam de notificaciones.

---

## 5. Tests de aceptación

### Archivo: `tests/hu10/test_domain_escalacion.py` (dominio, sin BD)

| Test | Escenario | Resultado esperado |
|---|---|---|
| `test_critico_sin_seguimiento_supera_24h_escala` | Crítico > 24h | Lista resultado con 1 elemento |
| `test_critico_exactamente_24h_escala` | Crítico = 24h (límite) | Escala (umbral es ≥) |
| `test_critico_menos_24h_no_escala` | Crítico < 24h | Lista vacía |
| `test_alto_supera_48h_escala` | Alto > 48h | Escala |
| `test_alto_menos_48h_no_escala` | Alto < 48h | No escala |
| `test_medio_supera_72h_escala` | Medio > 72h | Escala |
| `test_medio_menos_72h_no_escala` | Medio < 72h | No escala |
| `test_seguimiento_reciente_reinicia_contador` | Alerta 50h, seguimiento 10h → no escala | Escenario Gherkin 2 |
| `test_lista_mixta_solo_escala_los_que_superan_umbral` | 4 alertas, solo 2 superan | 2 en resultado |
| `test_lista_vacia_retorna_vacia` | Lista vacía | Lista vacía |
| `test_umbrales_definidos_para_todos_los_niveles` | Constante completa | Sin KeyError |

### Archivo: `tests/hu10/test_check_escalamientos.py` (integración, con BD)

| Test | Escenario Gherkin | Resultado esperado |
|---|---|---|
| `test_alerta_critica_sin_seguimiento_mas_24h_escala` | Crítico > 24h sin seg. | `LogAuditoriaORM` con `ALERTA_ESCALADA` |
| `test_alerta_alta_sin_seguimiento_mas_48h_escala` | Alto > 48h sin seg. | Log creado |
| `test_alerta_media_sin_seguimiento_mas_72h_escala` | Medio > 72h sin seg. | Log creado |
| `test_seguimiento_reciente_reinicia_contador_no_escala` | Alerta 50h + seg 10h | 0 logs |
| `test_alerta_critica_menos_24h_no_escala` | Crítico < 24h | 0 logs |
| `test_alerta_cerrada_no_se_evalua` | Estado cerrada | 0 logs |
| `test_alerta_remitida_no_se_evalua` | Estado remitida | 0 logs |
| `test_escalamiento_es_idempotente_no_duplica_log` | Cron ejecuta 2 veces | Solo 1 log |
| `test_multiples_alertas_solo_las_que_superan_umbral` | 3 alertas distintas | 2 logs |

**Total: 20 tests** — 11 de dominio + 9 de integración.

---

## 6. Tabla resumen de archivos

| Archivo | Capa | Descripción |
|---|---|---|
| `at360/application/dtos/escalacion_dto.py` | Application | DTO de datos para evaluar escalamiento |
| `at360/application/use_cases/escalar_alertas.py` | Application | Lógica de umbrales, zero-Django |
| `at360/adapters/db/alertas/management/__init__.py` | Adapter | Módulo Python (vacío) |
| `at360/adapters/db/alertas/management/commands/__init__.py` | Adapter | Módulo Python (vacío) |
| `at360/adapters/db/alertas/management/commands/check_escalamientos.py` | Adapter | Management command + audit log |
| `tests/hu10/__init__.py` | Tests | Módulo Python |
| `tests/hu10/test_domain_escalacion.py` | Tests | 11 tests de dominio puro |
| `tests/hu10/test_check_escalamientos.py` | Tests | 9 tests de integración con BD |

**Modelos reutilizados (sin modificar):**
- `AlertaORM` — `at360/adapters/db/alertas/models.py`
- `SeguimientoORM` — `at360/adapters/db/seguimientos/models.py`
- `LogAuditoriaORM` — `at360/adapters/db/usuarios/models.py`
- `DjangoAuditoriaRepository` — `at360/adapters/db/usuarios/repositories.py`

**Sin cambios en:**
- `config/settings.py` — no se añaden apps ni dependencias
- `config/urls.py` — no hay endpoints HTTP nuevos
- `requirements.txt` — no hay dependencias nuevas

---

## 7. Criterios de aceptación verificados

| Criterio (Taiga) | Implementado | Cómo |
|---|---|---|
| Alerta crítica escala al Coordinador tras 24h sin seguimiento | ✅ | `UMBRALES_HORAS['critico'] = 24` |
| Alerta alta escala tras 48h | ✅ | `UMBRALES_HORAS['alto'] = 48` |
| Alerta media escala tras 72h | ✅ | `UMBRALES_HORAS['medio'] = 72` |
| Contador se reinicia desde el último seguimiento | ✅ | `referencia = ultimo_seg.timestamp if ultimo_seg else alerta.timestamp` |
| Docente recibe aviso de escalamiento | ✅ (stub) | `logger.warning(...)` — email real cuando se configure servicio |
| Coordinador recibe notificación urgente | ✅ (stub) | Misma estrategia que `application/tasks.py` |
| Proceso se ejecuta cada 30 min | ✅ | Railway Cron Job `*/30 * * * *` |
| Registro en audit log | ✅ | `DjangoAuditoriaRepository.registrar(evento='ALERTA_ESCALADA')` |
| Sin escalamiento duplicado (idempotencia) | ✅ | `ya_escaladas` set desde `LogAuditoriaORM` |
| Alertas cerradas/remitidas no se procesan | ✅ | `filter(estado__in=['activa', 'en_seguimiento'])` |

**Pendiente (Andrés — frontend):**
- Vista de notificación de escalamiento en el dashboard del Coordinador
- Indicador visual de "escalada por inactividad" en la lista de alertas
