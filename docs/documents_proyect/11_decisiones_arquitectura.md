# 11 — Decisiones de Arquitectura y Matriz de Trazabilidad: Alerta Temprana 360

**Versión:** 2.0  
**Fecha:** 2026-05-21  
**Estado:** Consolidado — refleja todas las decisiones hasta el cierre del Sprint 2

---

## 1. Registro de Decisiones de Arquitectura (ADR)

Cada ADR documenta una decisión significativa: qué se decidió, por qué, y qué alternativas se descartaron.

---

### ADR-001 | Sin Celery — Escalamiento Automático con Management Command + Railway Cron Job

| Campo | Detalle |
| :--- | :--- |
| **ID** | ADR-001 |
| **Título** | Reemplazar Celery Beat por Django Management Command + Railway Cron Job para el escalamiento automático de alertas (HU-10) |
| **Estado** | ✅ **Aceptada e implementada** |
| **Contexto** | El Sprint Backlog (`09_sprint_backlog.md`) especificaba una tarea Celery Beat (T-10.1) para verificar cada 30 minutos las alertas sin seguimiento y escalarlas al nivel jerárquico superior. El Product Backlog (PB-19) asignaba 5 SP a "Configuración Celery + Redis para colas asíncronas". |
| **Decisión** | Se implementó el escalamiento como un **Django Management Command** (`python manage.py check_escalamientos`) que se ejecuta mediante el **Cron Job de Railway** con la expresión `*/30 * * * *`. |
| **Justificación** | 1. **Celery no estaba instalado** en el proyecto y requiere Redis como infraestructura adicional, lo que añade costos operativos en Railway. 2. **El volumen actual no justifica una cola de tareas**: el escalamiento evalúa alertas activas (< 100 en una institución típica) cada 30 minutos — no hay picos de procesamiento. 3. **Un Management Command es nativo de Django**: no requiere dependencias externas, se prueba con `call_command` en los tests, y el Cron Job de Railway es gratuito. 4. **Los criterios de aceptación de HU-10 se cumplen exactamente** con esta implementación. |
| **Alternativas descartadas** | **Celery Beat + Redis**: Requería instalar `celery`, `redis-py`, configurar un worker process y un broker Redis. Para el MVP académico, esta complejidad no se justifica. |
| **Consecuencias** | **Positivas:** Sin dependencias externas de infraestructura de colas; tests más simples (no se necesita mockear Redis); despliegue más liviano (un solo proceso Django). **Negativas:** La verificación es síncrona (el Management Command bloquea hasta terminar). Si en el futuro se necesitan notificaciones push o email reales con alta concurrencia (>1000 alertas por ciclo), podría necesitarse Celery. |
| **Evidencia de implementación** | `at360/adapters/db/alertas/management/commands/check_escalamientos.py` — verifica `LogAuditoriaORM` para idempotencia. `at360/application/use_cases/escalar_alertas.py` — lógica pura de umbrales (dominio). `tests/hu10/` — 12 tests de aceptación. |
| **Referencias** | HU-10, RF-07, RB-25, PB-19, T-00.5, T-10.1 |

---

### ADR-002 | Arquitectura Hexagonal (Ports & Adapters) como Estilo Arquitectónico

| Campo | Detalle |
| :--- | :--- |
| **ID** | ADR-002 |
| **Título** | Adoptar Arquitectura Hexagonal para el core del sistema |
| **Estado** | ✅ **Aceptada e implementada** |
| **Contexto** | Se definió que la lógica de negocio debe ser independiente de frameworks, bases de datos y canales de entrega para garantizar testabilidad, intercambiabilidad y cumplimiento de privacidad (Ley 1581). |
| **Decisión** | Organizar el código en tres capas: `domain/` (entidades puras, servicios de dominio), `ports/` (interfaces ABC), `adapters/` (implementaciones concretas: DRF, Django ORM, etc.). |
| **Justificación** | Garantiza que la lógica de datos de menores esté aislada de la infraestructura concreta. Si Supabase se reemplaza, solo cambia `adapters/db/`. |
| **Consecuencias** | Los casos de uso (`application/use_cases/`) dependen de puertos, nunca de implementaciones concretas. Los tests de dominio son puros (sin base de datos). |
| **Referencias** | `04_estrategia_tecnica.md`, `at360/domain/`, `at360/ports/`, `at360/adapters/` |

---

### ADR-003 | RBAC con Roles Fijos + RLS en Base de Datos

| Campo | Detalle |
| :--- | :--- |
| **ID** | ADR-003 |
| **Título** | Control de acceso con roles fijos (N1-N5) y aislamiento por RLS |
| **Estado** | ✅ **Aceptada e implementada** |
| **Contexto** | El sistema gestiona datos sensibles de menores (Ley 1581). Se requiere garantizar que un Docente solo vea sus estudiantes, un Coordinador solo su sede, etc. |
| **Decisión** | Roles fijos con 5 niveles de acceso Documentados en `02_matriz_actores.md`. Aislamiento RLS planificado en Supabase. Validación adicional en las DRF views por `sede_id` y `grupo_id`. |
| **Referencias** | RF-01, `02_matriz_actores.md` |

---

### ADR-004 | JWT con Token Blacklist para Invalidación de Sesiones

| Campo | Detalle |
| :--- | :--- |
| **ID** | ADR-004 |
| **Título** | Autenticación JWT con lista negra de tokens para revocación inmediata |
| **Estado** | ✅ **Aceptada e implementada** |
| **Contexto** | La HU-04 (Revocación de Vínculo Padre) exige que al revocar el acceso de un Padre, su sesión activa se invalide en menos de 60 segundos. JWT puro no permite invalidación. |
| **Decisión** | Usar `djangorestframework-simplejwt` para emisión + verificación de tokens, con una tabla `token_blacklist` en PostgreSQL donde se registran los JWT revocados. Cada request verifica si el token está en la lista negra antes de procesarlo. |
| **Referencias** | HU-04, RF-09, RB-36 |

---

### ADR-005 | Semáforo Amarillo para Novedades de Matrícula (HU-13)

| Campo | Detalle |
| :--- | :--- |
| **ID** | ADR-005 |
| **Título** | Tercer estado de semáforo ("amarillo") para estudiantes llegados por Delta-CSV |
| **Estado** | ✅ **Aceptada e implementada** |
| **Contexto** | HU-03 introdujo semáforo verde/rojo para indicar si un Docente ha confirmado activamente su lista de estudiantes. HU-13 añade un caso nuevo: estudiantes que llegan al grupo por carga incremental (traslado o nueva asignación) sin que el Docente los haya elegido. Usar "rojo" no era correcto — el Docente no ha vencido su confirmación, simplemente tiene una novedad pendiente. |
| **Decisión** | Agregar campo `novedad_pendiente: bool` en `GrupoAsignacion` (dominio) y `GrupoAsignacionORM` (ORM). El método `semaforo()` retorna `'amarillo'` si `novedad_pendiente=True`, con prioridad sobre el semáforo verde/rojo. El amarillo se borra cuando el Docente confirma su grupo. |
| **Justificación** | Tres estados claros: verde (confirmado y vigente), amarillo (novedad no revisada), rojo (confirmación vencida). El amarillo exige acción del Docente pero no bloquea su acceso — es un aviso, no una restricción. |
| **Alternativas descartadas** | Reusar "rojo": confundiría novedad con confirmación vencida. Sin estado intermedio: perderíamos información sobre el origen de la asignación. |
| **Consecuencias** | Migración de base de datos `0002_novedad_pendiente.py` en `grupos`. `AceptarTraspasoUseCase` (HU-11) usa `crear_asignacion(novedad_pendiente=False)` — un traspaso aceptado voluntariamente no es novedad. |
| **Evidencia de implementación** | `at360/domain/grupo.py` — campo y método `semaforo()`. `at360/adapters/db/grupos/models.py` — `BooleanField(default=False)`. `tests/hu13/` — 3 tests de dominio de semáforo. |
| **Referencias** | HU-13, RF-06, RF-11, HU-03 |

---

### ADR-006 | Hand-off con Expiración Automática a 48 Horas (HU-11)

| Campo | Detalle |
| :--- | :--- |
| **ID** | ADR-006 |
| **Título** | Expiración de TraspasoResponsabilidad a las 48 horas sin respuesta |
| **Estado** | ✅ **Aceptada e implementada** |
| **Contexto** | RF-09 exige que cuando un Docente inicia un Hand-off, el receptor tenga un tiempo límite para responder. La sesión /grill-me (2026-04-30) estableció el requisito RB-38: si nadie acepta en 48h se genera alerta al Rector. Se debía decidir cómo implementar el timeout sin bloquear la aplicación. |
| **Decisión** | Implementar la lógica de expiración en el dominio puro (`TraspasoResponsabilidad.esta_expirado()`) y resolverla con un Management Command (`check_traspasos_expirados`) ejecutado por Railway Cron Job cada hora (`0 * * * *`). |
| **Justificación** | Mismo patrón que ADR-001 (HU-10): Management Command + Cron Job evita Redis/Celery. La granularidad de 1 hora es suficiente para un umbral de 48h. |
| **Alternativas descartadas** | Celery Beat: complejidad no justificada (ADR-001). Webhook con timestamp: requería infraestructura adicional. |
| **Consecuencias** | Un traspaso expirado queda en estado `'expirado'` en BD con evento `TRASPASO_EXPIRADO` en auditoría. El Docente origen permanece responsable. |
| **Evidencia de implementación** | `at360/domain/handoff.py` — `esta_expirado()`. `at360/adapters/db/traspasos/management/commands/check_traspasos_expirados.py`. `tests/hu11/` — 16 tests (incluye expiración). |
| **Referencias** | HU-11, RF-09, RB-38, ADR-001 |

---

### ADR-007 | Pipeline CI/CD con GitHub Actions (3 Jobs)

| Campo | Detalle |
| :--- | :--- |
| **ID** | ADR-007 |
| **Título** | Pipeline de integración continua con tres jobs separados: domain-tests, integration-tests, deploy |
| **Estado** | ✅ **Aceptada e implementada** |
| **Contexto** | El equipo necesitaba garantía automática de que cada push a `feature/*` o `main` no rompe tests ni la arquitectura hexagonal. |
| **Decisión** | Tres jobs en `.github/workflows/ci.yml`: (1) `domain-tests` — corre tests puros de dominio con `unittest` sin dependencias de Django; (2) `integration-tests` — corre tests de API con SQLite en memoria; (3) `deploy` — dispara despliegue en Railway solo cuando el push es a `main`. |
| **Justificación** | Separar domain-tests garantiza que el dominio nunca acumule dependencias de framework. El deploy solo en `main` protege producción. SQLite en CI evita necesitar conexión a Neon en el pipeline. |
| **Alternativas descartadas** | Un solo job: mezclaría tiempos de fallo y haría difícil identificar si el problema es de dominio o de integración. |
| **Consecuencias** | Todo PR debe pasar los dos primeros jobs antes de mergear. El deploy a Railway es automático en main sin intervención manual. |
| **Evidencia de implementación** | `.github/workflows/ci.yml` |
| **Referencias** | ADR-002, RNF-01 |

---

## 2. Matriz de Trazabilidad Completa

Esta matriz traza cada requisito desde su origen en la primera reunión con el profesor (stakeholder) hasta su estado actual de implementación.

### Convenciones

| Columna | Significado |
| :--- | :--- |
| **Origen** | Documento o sesión donde se originó el requisito |
| **RF** | Requisito Funcional en `03_matriz_requisitos.md` |
| **HU** | Historia de Usuario en `06_historias_usuario.md` |
| **Sprint** | Sprint asignado |
| **Estado** | Por hacer · En Progreso · ✅ Completado · ❌ Eliminado |

---

| # | Origen | RF | HU | Descripción | Sprint | Estado | Evidencia |
|---|--------|:--:|:--:|-------------|:------:|:------:|-----------|
| 1 | Primera reunión (AT360_reunion_cliente.md) | RF-01 | HU-01 | Registro de Docente con rol y sede | Sprint 1 | ✅ Completado | `at360/adapters/api/usuarios/`, `tests/hu01/` |
| 2 | Primera reunión (pregunta 1 al profesor) | RF-01 | HU-02 | Vinculación de Padre mediante OTP | Sprint 1 | ✅ Completado | `at360/adapters/api/vinculos/`, `tests/hu02/` |
| 3 | Grill-me / análisis de privacidad | RF-09 | HU-04 | Revocación de acceso de Padre | Sprint 1 | ✅ Completado | `at360/adapters/api/vinculos/views.py`, `tests/hu04/` |
| 4 | Primera reunión (RF-01 original) + pivot SED | RF-02 | HU-05 | Registro de alerta en módulo SED | Sprint 1 | ✅ Completado | `at360/adapters/api/alertas/`, `tests/hu05/` |
| 5 | Primera reunión (RF-05 original) | RF-05 | HU-09 | Bitácora de seguimiento | Sprint 1 | ✅ Completado | `at360/adapters/api/seguimientos/`, `tests/hu09/` |
| 6 | Primera reunión (escenario de excepción) | RF-07 | HU-10 | Escalamiento automático de alerta no atendida | Sprint 1 | ✅ **Completado** | `at360/application/use_cases/escalar_alertas.py`, `tests/hu10/` |
| 7 | Primera reunión (RF-04 original) | RF-06 | HU-12 | Carga masiva CSV — Triage automático | Sprint 1 | ✅ **Completado** | `at360/adapters/api/datos/`, `at360/application/use_cases/cargar_datos_masivos.py`, `tests/hu12/` — 18 tests |
| 8 | Análisis de HU-14 / dashboard | RF-08 | HU-14 | Historial 360 del estudiante | Sprint 1 | ✅ Completado | `at360/adapters/api/historial/`, `tests/hu14/` |
| 9 | Decisión de arquitectura (ADR-002) | — | — | Arquitectura Hexagonal | Sprint 1 | ✅ Completado | Toda la estructura `at360/` |
| 10 | Decisión de privacidad (Ley 1581) | RF-01 | — | RBAC + RLS | Sprint 1 | ✅ Completado | `at360/adapters/db/usuarios/models.py` |
| 11 | Decisión de diseño (ADR-001) | RF-07 | HU-10 | **Sin Celery — Management Command + Railway Cron Job** | Sprint 1 | ✅ **Completado** | `check_escalamientos.py`, Railway Cron `*/30 * * * *` |
| 12 | Pivot estratégico SED | RF-02 | — | 6 módulos SED (MOD-01 a MOD-06) | Sprint 1 | ✅ Completado | `at360/adapters/db/alertas/models.py` |
| 13 | Pivot estratégico SED | RF-03 | — | Motor de indicadores indirectos (MOD-06 automático vía CSV) | Sprint 2 | ✅ **Completado** | `cargar_datos_masivos.py` → `_activar_motor_riesgo()` |
| 14 | Análisis de checklist (HU-06) | RF-10 | HU-06 | Checklist SED obligatorio | Sprint 2 | ✅ **Completado** | `tests/hu06/test_checklist_sed.py` — Django TestCase |
| 15 | Análisis de dashboard (HU-03) | RF-11 | HU-03 | Confirmación Activa de Grupo + semáforo verde/rojo/amarillo | Sprint 2 | ✅ **Completado** | `at360/domain/grupo.py`, `at360/application/use_cases/confirmar_grupo.py`, `tests/hu03/` — 17 tests |
| 16 | Análisis de continuidad (HU-11) | RF-09 | HU-11 | Hand-off de caso activo (TraspasoResponsabilidad, expiración 48h) | Sprint 2 | ✅ **Completado** | `at360/domain/handoff.py`, `at360/application/use_cases/traspaso_responsabilidad.py`, `tests/hu11/` — 16 tests |
| 17 | Análisis de ingesta (HU-13) | RF-06 | HU-13 | Delta-CSV incremental + semáforo amarillo + bloqueo RETIRO | Sprint 2 | ✅ **Completado** | `at360/application/use_cases/cargar_delta_csv.py`, `tests/hu13/` — 21 tests |
| 18 | Decisión de infraestructura | — | — | Pipeline CI/CD GitHub Actions (domain-tests / integration-tests / deploy) | Sprint 1 | ✅ **Completado** | `.github/workflows/ci.yml` |

### 2.1 Trazabilidad de Decisión: Sin Celery (ADR-001)

Esta sub-matriz muestra la trazabilidad completa de la decisión de no usar Celery:

| Artefacto | Referencia original | Cambio aplicado |
|-----------|-------------------|-----------------|
| `04_estrategia_tecnica.md` §2 | "colas de tareas (Celery + Redis)" | Se agregó **ADR-001** como nota al pie: reemplazado por Management Command |
| `04_estrategia_tecnica.md` §5.2 | `SendNotificationCommand` → Redis | Actualizado a "Management Cmd / futuro Celery" |
| `04_estrategia_tecnica.md` §5.5 | "Celery gestiona los Commands asíncronos" | Reemplazado por "Management Command ejecutado por Cron Job" |
| `05_especificacion_requisitos.md` RB-25 | "cada 30 minutos mediante tarea programada (Celery Beat)" | Actualizado a "Management Command + Railway Cron Job" |
| `06_historias_usuario.md` HU-10 | — | Se agregó **Nota de implementación** con ADR-001 |
| `07_diagramas_uml.md` §2 | Diagrama con Celery Worker + Redis | Actualizado a Cron Job + Management Command |
| `08_product_backlog.md` PB-19 | "Configuración Celery + Redis" (5 SP) | Tachado, marcado como **Sustituido** — costo 0 |
| `09_sprint_backlog.md` T-00.5 | "Configurar Celery + Redis" (1h) | Marcado como **Completado (Sin Celery)** |
| `09_sprint_backlog.md` T-10.1 | "Tarea Celery Beat" (1h) | Actualizado a "Management Command check_escalamientos" |
| `09_sprint_backlog.md` Riesgos | Riesgo: Celery + Redis no instalados | **Riesgo eliminado** por ADR-001 |
| `tests/hu10/test_check_escalamientos.py` | — | 12 tests incluyendo **idempotencia** (test_escalamiento_es_idempotente_no_duplica_log) |
| `requirements.txt` | — | **Celery no aparece** en las dependencias |
| `config/settings.py` | — | No hay configuración de Celery |
| Railway Cron Job | — | Configurado como `*/30 * * * *` ejecutando `python manage.py check_escalamientos` |

---

## 3. Evolución del Proyecto: De la Primera Reunión al Estado Actual

### 3.1 Primera Reunión con el Profesor (Cliente) — 2026-02-XX

**Problema planteado inicialmente:**  
Sistema de alerta temprana para riesgo académico universitario. El enfoque era detectar estudiantes con bajo rendimiento y notificar tutores académicos.

**Artefactos producidos:** Lista informal de funcionalidades sin RF numerados, 3 roles básicos (Docente, Coordinador, Admin), stack Django + PostgreSQL.

---

### 3.2 Pivote al Contexto Escolar SED — 2026-03-XX

**Detonante:** El cliente redirigió el alcance hacia colegios colombianos bajo **Ley 1620/2013** (Convivencia Escolar) y el **protocolo SED de Bogotá** (6 módulos de riesgo).

| Dimensión | Antes (Universidad) | Después (Colegio SED) |
| --- | --- | --- |
| Marco legal | Sin restricción específica | Ley 1581/2012 (datos de menores) + Ley 1620/2013 |
| Tipos de alerta | Bajo rendimiento académico | 6 módulos: MOD-01 (violencia), MOD-02 (vulnerabilidad), MOD-03 (acoso), MOD-04 (embarazo), MOD-05 (deserción), MOD-06 (académico) |
| Roles | 3 básicos | 5 niveles de acceso (N1-N5) |
| Acudientes | No aplica | Acceso restringido vía OTP + revocación inmediata |
| Escalamiento | Notificación simple | Automático por tiempo según criticidad (24/48/72h) |
| Checklist | No aplica | Checklist SED obligatorio tiempo/modo/lugar (RF-10) |

---

### 3.3 Sesión /grill-me de Requerimientos — 2026-04-30

**Hallazgos críticos que ampliaron el alcance:**

1. **RF-09 incompleto:** Faltaba el traspaso de responsabilidad cuando un docente cambia de grupo (Hand-off).
2. **RB-37 nuevo:** Alertas activas bloquean la desvinculación manual de un estudiante.
3. **RB-38 nuevo:** Si nadie acepta un hand-off en 48h, se genera alerta al Rector.
4. **RF-11 nuevo (Confirmación activa):** El docente debe verificar su lista de estudiantes cada 15 días. Sin confirmación, se ocultan detalles de alertas.

**Artefactos actualizados:** `05_especificacion_requisitos.md` (RB-37, RB-38, sección RF-11), `08_product_backlog.md` (PB-04 HU-03, PB-05 HU-11), HU-11 (Hand-off) añadida.

---

## 4. Evolución de Requisitos Funcionales

*Muestra cómo cambió cada RF desde la primera reunión hasta el estado actual.*

| RF | Nombre | Estado Original | Estado Actual | Causa del Cambio |
| --- | --- | --- | --- | --- |
| RF-01 | Gestión de Acceso | Básico: login/logout | JWT 8h, token blacklist, OTP padre, 5 niveles RBAC, RLS Supabase | Pivote a colegios + Ley 1581/2012 (datos de menores) |
| RF-02 | Registro de Alertas | Sin módulos definidos | 6 módulos SED (MOD-01 a MOD-06) con estados y triage de criticidad | Adopción protocolo SED Bogotá + Ley 1620/2013 |
| RF-03 | Detección Riesgo Académico | Foco principal original | Módulo secundario (MOD-06), detectado vía carga CSV | Pivote: el foco pasó a convivencia; lo académico quedó integrado |
| RF-04 | Notificaciones | Emails básicos | Multi-canal (email + in-app), < 2 min para críticas, stubs Sprint 1 | Requerimiento de respuesta rápida para casos críticos escolares |
| RF-05 | Bitácora de Seguimiento | No documentado en v0 | Registro inmutable con timestamp servidor, reinicia contador de escalamiento | Emergió al analizar flujo completo de escalamiento |
| RF-06 | Carga Masiva CSV | Importación simple | Delta-CSV incremental + validación + novedades de matrícula | Necesidad real de actualización parcial sin recargar todo |
| RF-07 | Escalamiento Automático | No existía | Umbrales por criticidad (24/48/72h), idempotente, cron 30 min | Escenario excepción: "¿qué pasa si nadie responde?" |
| RF-08 | Dashboard y Visibilidad | Dashboard único | 4 dashboards por rol + Historial 360 consolidado | Cada rol tiene métricas y acciones específicas distintas |
| RF-09 | Gestión de Vínculos | Solo revocación padre | Revocación + Hand-off de responsabilidad (RB-37, RB-38) + timeout 48h | /grill-me 2026-04-30: docentes pueden cambiar de grupo en cualquier momento |
| RF-10 | Checklist SED | No existía | Checklist obligatorio (tiempo/modo/lugar) + visto bueno Coordinador + firma digital | Marco SED requiere documentación estándar para despacho externo |
| RF-11 | Confirmación de Vigencia | No existía | Confirmación activa cada 15 días, semáforo visual, bloqueo si vencida | /grill-me 2026-04-30: docentes con grupos cambiantes necesitan validación periódica |

---

## 5. Evolución de Requisitos No Funcionales

| RNF | Nombre | Especificación Original | Especificación Actual | Cambio |
| --- | --- | --- | --- | --- |
| RNF-01 | Disponibilidad | "alta disponibilidad" (vago) | 99.5% uptime, errores críticos notificados en < 5 min | Cuantificado para poder medir y verificar |
| RNF-02 | Rendimiento | Sin especificación | p99 < 800ms en pico 10k usuarios, 500 TPS mínimo | Requerimiento 10k usuarios explicitado por el cliente |
| RNF-03 | Seguridad y Privacidad | Login básico | JWT + token blacklist, RLS por sede_id/grupo_id/caso_id, cumplimiento Ley 1581 | Pivote: datos de menores requieren protección legal obligatoria |
| RNF-04 | Escalabilidad | "debe escalar" (vago) | Auto-scaling < 60s al 70% CPU, Read Replicas para dashboards (Sprint 3) | ADR-001: Railway Cron como alternativa sostenible al Celery |
| RNF-05 | Usabilidad | No documentado | Responsive mobile-first, registro alerta < 3 min | Docentes en campo necesitan acceso rápido desde móvil |
| RNF-06 | Resiliencia de Notificaciones | No documentado | Canal respaldo in-app si SMTP falla (Sprint 2), stub en Sprint 1 | Análisis de excepción: "¿qué pasa si el email falla durante una crisis?" |

---

## 6. Lecciones Aprendidas

### Sprint 1 — Refinamiento de Estimaciones

| Ítem | Estimación original | Real | Diferencia | Causa |
|------|:-------------------:|:----:|:----------:|-------|
| PB-19 (Celery → Management Cmd) | 5 SP | 0 SP | -5 SP | Se descartó Celery + Redis al determinar que no se justificaba para el volumen actual (ADR-001) |
| T-10.1 (Management Command) | 1h | ~0.5h | -0.5h | El Management Command es nativo de Django; la lógica de umbrales ya existía en el caso de uso puro |
| HU-10 (Escalamiento completo) | 5 SP | ~3 SP | -2 SP | Sin Celery, el escalamiento se implementó como un comando simple + tests existentes de dominio |

### Conclusión

La decisión de **no usar Celery** (ADR-001) liberó aproximadamente **5 SP** del Sprint 1, que se redistribuyeron a otras HUs. La implementación con Management Command + Railway Cron Job cumple al 100% los criterios de aceptación de HU-10, es idempotente, testeable, y no añade dependencias externas.

### Lecciones de proceso

1. **Pivote de dominio tardío es costoso:** El cambio de universidad a colegio SED ocurrió después de tener el backlog inicial, requiriendo reescribir el 60% de los RFs. La sesión /grill-me debería ocurrir antes del primer backlog, no después.
2. **ADRs deben registrarse al momento de la decisión:** ADR-001 (sin Celery) fue tomada en implementación pero no documentada formalmente hasta la retrospectiva, causando confusión sobre si PB-19 estaba cancelado o suspendido.
3. **auto_now_add en tests requiere workaround sistemático:** La restricción de Django requiere `.update()` post-creación para backdatear timestamps. Este patrón debe ser estándar de equipo para tests de integración.
4. **Encoding Taiga API:** La API no acepta caracteres especiales UTF-8 (em dashes, tildes) vía `requests`. Solución: `json.dumps(payload, ensure_ascii=True).encode('ascii')`.
5. **Idempotencia pertenece al adaptador, no al dominio:** El use case recibe la lista ya filtrada; el management command es quien verifica el audit log. Esta separación fue la decisión correcta.
6. **Zero-Django Policy requiere enforcement activo:** Sin linting o code review estricto la regla tiende a violarse por conveniencia. Recomendación: test de importación que falle si `domain/` importa `django.*`.
7. **Read Replicas postergadas correctamente a Sprint 3:** El QueryBus de CQRS ya está preparado para rutear queries a la réplica cuando sea necesario — la separación fue una inversión acertada.
8. **Railway Cron tiene techo de escala conocido:** Si el volumen crece o se necesita granularidad < 5 min, se requiere migración a Celery. Documentar umbral en README técnico.

---

## 7. Deuda Técnica Documentada

| ID | Deuda | Impacto | Sprint para resolver | Referencia |
| --- | --- | --- | --- | --- |
| DT-01 | Notificaciones email reales (stub actual con `logger.warning`) | Coordinador no recibe email cuando hay escalamiento real | Sprint 2 | ADR-001, PB-20 |
| DT-02 | ~~HU-12 PR #11 — 5 problemas arquitecturales (Iván)~~ | ~~Bloquea cierre de Sprint 1~~ | ~~Sprint 1 (urgente)~~ | **Resuelto** — PR #11 mergeado a main |
| DT-03 | Read Replicas Supabase | Dashboards de directivos no optimizados para 10k usuarios | Sprint 3 | PB-21, RNF-04 |
| DT-04 | Exportar historial 360 a PDF | Funcionalidad Could Have del Historial 360 | Sprint 3 | PB-15 |
| DT-05 | Frontend HU-10 — indicador visual "escalada por inactividad" | Coordinador ve el escalamiento en log pero no en UI | Sprint 2 | HU-10_resumen §7 |
| DT-06 | Frontend HU-14 — vistas T-14.2 (Coordinador) y T-14.3 (Padre restringido) | Historial 360 incompleto en la UI | Sprint 2 | HU-14 |
| DT-07 | Test de importación Zero-Django Policy | Sin enforcement automático de la regla arquitectural | Sprint 2 | ADR-002 |

---

*Documento preparado por el equipo Alerta Temprana 360.*  
*Versión 2.0 — Actualizado al cierre Sprint 2: ADR-005 (semáforo amarillo), ADR-006 (hand-off 48h), ADR-007 (CI/CD), trazabilidad Sprint 2 completa — 2026-05-21.*  
*Se actualiza en cada Sprint Review con nuevas decisiones arquitecturales.*
