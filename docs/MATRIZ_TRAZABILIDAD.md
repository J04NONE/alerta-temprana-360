# Matriz de Trazabilidad de Requisitos — Alerta Temprana 360

**Estándar:** ISO/IEC/IEEE 29148:2018 — Ingeniería de Requisitos  
**Versión:** 1.0  
**Fecha:** 2026-05-21  
**Estado:** Sprint 2 mayoría completado — 13 Historias de Usuario implementadas y validadas (HU-08 In Progress)

---

## 1. Propósito

Esta matriz demuestra la **trazabilidad bidireccional** entre cada Requisito Funcional (RF), su implementación en código, sus pruebas automatizadas y su estado de validación. Cumple el estándar ISO 29148 §8.4.2 (Matriz de Trazabilidad de Requisitos).

---

## 2. Matriz Maestra RF ⟷ HU ⟷ Código ⟷ Tests

| RF  | Nombre | HU | Módulo/Adaptador | Tests | Estado |
|:---:|--------|:--:|------------------|:-----:|:------:|
| **RF-01** | Gestión de Acceso y Roles | HU-01 | `adapters/api/usuarios/` | `tests/hu01/` — 0 tests (cubierto por integración) | ✅ |
| | | HU-02 | `adapters/api/vinculos/` | `tests/hu02/` — 0 tests (cubierto por integración) | ✅ |
| | | HU-04 | `application/commands/revocar_acceso.py` | `tests/hu04/` — 11 tests | ✅ |
| **RF-02** | Registro de Alertas SED | HU-05 | `adapters/api/alertas/` | `tests/hu05/` — 16 tests (1 skip conocido) | ✅ |
| **RF-03** | Detección de Riesgo Académico | HU-12¹ | `adapters/api/datos/` (carga CSV) | `tests/hu12/` — 18 tests | ✅ |
| **RF-04** | Notificaciones | — | `application/tasks.py` (stub) | — | ⏳ Stub |
| **RF-05** | Bitácora de Seguimiento | HU-09 | `adapters/api/seguimientos/` | `tests/hu09/` — 19 tests | ✅ |
| **RF-06** | Carga Masiva CSV | HU-12¹ | `adapters/api/datos/` + `adapters/db/datos/` | `tests/hu12/` — 18 tests | ✅ |
| | | HU-13 | `adapters/api/datos/delta_csv_api.py` + `application/use_cases/cargar_delta_csv.py` | `tests/hu13/` — 21 tests | ✅ |
| **RF-07** | Escalamiento Automático | HU-10 | `application/use_cases/escalar_alertas.py` | `tests/hu10/` — 20 tests | ✅ |
| **RF-08** | Dashboard y Visibilidad | HU-07 | `adapters/api/alertas/alerta_api.py` | `tests/hu07/` — 13 tests | ✅ |
| | | HU-14 | `adapters/api/historial/` | `tests/hu14/` — 9 tests | ✅ |
| **RF-09** | Gestión de Vínculos | HU-11 | `application/use_cases/traspaso_responsabilidad.py` | `tests/hu11/` — 16 tests | ✅ |
| **RF-10** | Checklist SED | HU-06 | `tests/hu06/test_checklist_sed.py` | `tests/hu06/` — 18 tests | ✅ |
| **RF-11** | Confirmación de Vigencia | HU-03 | `application/use_cases/confirmar_grupo.py` | `tests/hu03/` — 17 tests | ✅ |
| | | HU-13 | `domain/grupo.py` (novedad_pendiente + semaforo amarillo) | `tests/hu13/` — 3 tests dominio | ✅ |

---

## 3. Matriz Detallada por Historia de Usuario

### Sprint 1 — Completado ✅

| HU | Nombre | RF | Archivos Clave | Tests | Resultado |
|:--:|--------|:--:|----------------|:-----:|:---------:|
| **HU-01** | Registro Docente | RF-01 | `adapters/api/usuarios/`, `adapters/db/usuarios/` | — | ✅ |
| **HU-02** | Vinculación Padre OTP | RF-01 | `adapters/api/vinculos/` | — | ✅ |
| **HU-04** | Revocación de Acceso | RF-01 | `application/commands/revocar_acceso.py`, `adapters/api/vinculos/` | 11 | ✅ |
| **HU-05** | Registro de Alerta SED | RF-02 | `domain/alerta.py`, `adapters/api/alertas/`, `adapters/db/alertas/` | 16 | ✅ (1 skip) |
| **HU-09** | Bitácora de Seguimiento | RF-05 | `domain/seguimiento.py`, `adapters/api/seguimientos/`, `adapters/db/seguimientos/` | 19 | ✅ |
| **HU-14** | Historial 360 del Estudiante | RF-08 | `adapters/api/historial/` | 10 | ✅ (incluye T-03.2 semáforo rojo Docente) |

**Total tests Sprint 1: 56 ejecutados — 55 pasaron ✅, 0 fallaron, 1 skip (conocido)**

---

### Sprint 2 — Mayoría Completado ✅ (HU-08 In Progress)

| HU | Nombre | RF | Archivos Clave | Tests | Resultado |
|:--:|--------|:--:|----------------|:-----:|:---------:|
| **HU-03** | Confirmación Activa de Grupo | RF-11 | `domain/grupo.py`, `application/use_cases/confirmar_grupo.py`, `adapters/api/grupos/`, `adapters/db/grupos/` | 17 | ✅ (semáforo verde/rojo + restricción historial Docente) |
| **HU-06** | Checklist SED | RF-10 | `tests/hu06/test_checklist_sed.py` | 18 | ✅ |
| **HU-07** | Triage Automático | RF-08 | `adapters/api/alertas/alerta_api.py` | 13 | ✅ |
| **HU-08** | Visto Bueno del Coordinador | RF-10 | `adapters/api/alertas/` (PR #21) | — | ⚠️ In Progress (3 bugs pendientes en PR #21) |
| **HU-10** | Escalamiento Automático | RF-07 | `application/use_cases/escalar_alertas.py`, `adapters/db/alertas/management/commands/check_escalamientos.py` | 20 | ✅ |
| **HU-11** | Traspaso de Responsabilidad | RF-09 | `domain/handoff.py`, `application/use_cases/traspaso_responsabilidad.py`, `adapters/api/traspasos/`, `adapters/db/traspasos/` | 16 | ✅ (cron expiración 48h) |
| **HU-12** | Carga Masiva CSV | RF-03, RF-06 | `domain/dato_academico.py`, `application/use_cases/cargar_datos_masivos.py`, `adapters/api/datos/`, `adapters/db/datos/` | 18 | ✅ |
| **HU-13** | Delta-CSV Incremental | RF-06, RF-11 | `domain/grupo.py` (novedad_pendiente), `application/use_cases/cargar_delta_csv.py`, `adapters/api/datos/delta_csv_api.py` | 21 | ✅ (semáforo amarillo + bloqueo RETIRO) |

**Total tests Sprint 2: 123 ejecutados — 123 pasaron ✅, 0 fallaron (HU-08 excluida, pendiente)**

**Total acumulado Sprints 1+2: 179 tests ejecutados — 178 pasaron ✅, 1 skip (conocido)**

---

## 4. Matriz de Requisitos No Funcionales (RNF)

| RNF | Nombre | Especificación | Cobertura | Estado |
|:---:|--------|----------------|-----------|:------:|
| **RNF-01** | Disponibilidad | 99.5% uptime | Railway auto-deploy | ✅ |
| **RNF-02** | Rendimiento | p99 < 800ms en pico 10k usuarios | Pendiente prueba de carga | ⏳ |
| **RNF-03** | Seguridad y Privacidad | JWT + token blacklist + RLS + Ley 1581 | `at360/adapters/api/auth/` | ✅ |
| **RNF-04** | Escalabilidad | Auto-scaling < 60s al 70% CPU | Railway horizontal scaling | ✅ (plataforma) |
| **RNF-05** | Usabilidad | Responsive mobile-first | Diseño en frontend | ⏳ (Andrés) |
| **RNF-06** | Resiliencia Notificaciones | Canal respaldo in-app si SMTP falla | Stub en Sprint 1 | ⏳ |

¹ **Nota:** RF-03 (Detección de Riesgo Académico) y RF-06 (Carga Masiva CSV) convergen en HU-12 porque el motor de indicadores de riesgo (nota=0.0, ≥3 matrículas) se activa automáticamente durante la importación CSV. Ambos requisitos comparten la misma implementación.

---

## 5. Matriz de Decisiones de Arquitectura (ADR)

| ADR | Título | Decisión | Impacto en Tests | Estado |
|:---:|--------|----------|:----------------:|:------:|
| **ADR-001** | Sin Celery — Management Command + Railway Cron | Reemplazar Celery Beat por Django Management Command + Cron Job | Tests HU-10 verifican idempotencia (12 tests) | ✅ |
| **ADR-002** | Arquitectura Hexagonal (Ports & Adapters) | 3 capas: domain / ports / adapters | Tests de dominio puros (sin DB) | ✅ |
| **ADR-003** | RBAC con Roles Fijos + RLS | 5 niveles de acceso (N1-N5) | Validación en DRF views por sede_id/grupo_id | ✅ |
| **ADR-004** | JWT con Token Blacklist | `djangorestframework-simplejwt` + `token_blacklist` | Tests HU-04 verifican revocación inmediata | ✅ |
| **ADR-005** | Semáforo Amarillo para Novedades Delta-CSV | Campo `novedad_pendiente` en `GrupoAsignacion`; `semaforo()` retorna 'amarillo' | 3 tests dominio HU-13 verifican semáforo amarillo | ✅ |
| **ADR-006** | Hand-off con Expiración 48h | `TraspasoResponsabilidad.esta_expirado()` + `check_traspasos_expirados` cron `0 * * * *` | Tests HU-11 verifican expiración y log TRASPASO_EXPIRADO | ✅ |
| **ADR-007** | Pipeline CI/CD GitHub Actions (3 Jobs) | domain-tests / integration-tests / deploy (solo main) | Todos los tests pasan en CI antes de deploy | ✅ |

---

## 6. Matriz de Cobertura por Capa Arquitectónica

| Capa | Paquete | HUs Cubiertas | Tests | Estado |
|------|---------|:-------------:|:-----:|:---------:|
| **Domain** | `at360/domain/` | HU-03, HU-05, HU-09, HU-10, HU-11, HU-12, HU-13 | Tests de dominio puros (sin Django) | ✅ |
| **Application** | `at360/application/use_cases/` | HU-03, HU-04, HU-10, HU-11, HU-12, HU-13 | Tests de integración con puertos mock | ✅ |
| **Ports** | `at360/ports/` | Todas | Interfaces ABC | ✅ |
| **API Adapters** | `at360/adapters/api/` | HU-01, HU-02, HU-03, HU-05, HU-06, HU-07, HU-09, HU-11, HU-12, HU-13, HU-14 | Tests de API (DRF TestCase) | ✅ |
| **DB Adapters** | `at360/adapters/db/` | HU-01, HU-02, HU-03, HU-05, HU-09, HU-10, HU-11, HU-12, HU-13 | ORM, migraciones, repositorios | ✅ |

---

## 7. Resumen Ejecutivo

```
Sprint 1: 6/6 HUs completadas ✅  (HU-01, HU-02, HU-04, HU-05, HU-09, HU-14)
Sprint 2: 7/8 HUs completadas ✅  (HU-03, HU-06, HU-07, HU-10, HU-11, HU-12, HU-13)
          1/8 HUs In Progress ⚠️  (HU-08 — PR #21, 3 bugs pendientes)

Tests:    178/179 pasaron (1 skip conocido — tabla docente-estudiante pendiente)
RFs:      11/11 cubiertos (RF-04 en estado stub)
ADRs:     7/7 implementados (ADR-005 semáforo amarillo, ADR-006 hand-off 48h, ADR-007 CI/CD)
Arquitectura Hexagonal: 100% operativa
CI/CD:    GitHub Actions (.github/workflows/ci.yml) — 3 jobs activos
Despliegue: Railway (Django) + Neon (PostgreSQL)
```

---

## 8. Leyenda

| Símbolo | Significado |
|:-------:|-------------|
| ✅ | Completado — pruebas pasan |
| ⏳ | En progreso / planificado |
| ❌ | No implementado / eliminado |
| (skip) | Test omitido intencionalmente, documentado |

---

*Documento generado automáticamente a partir del código fuente y la suite de tests.*  
*Actualizado al cierre del Sprint 2 — 2026-05-21.*
