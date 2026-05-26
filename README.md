# Alerta Temprana 360

Sistema de Soporte a Decisiones (DSS) para la detección proactiva de riesgo estudiantil en instituciones educativas colombianas. Implementa el protocolo SED con 6 módulos de riesgo y flujo completo de atención institucional (registro → checklist → visto bueno → seguimiento → escalamiento → hand-off).

---

## Estado del Proyecto

> **Última actualización:** 2026-05-21 — Sprint 1 y Sprint 2 completados. PR #21 (HU-08) mergeado. PR #33 (HU-11 frontend) pendiente.

### Sprint 1 — Cerrado ✅

| Ref | HU | Historia | Responsable | Estado Taiga |
|---|---|---|---|---|
| HU-01 | T-01.x | Registro de Docente por el Administrador | Michael + Iván + Andrés | ✅ Done |
| HU-02 | T-02.x | Vinculación de Padre mediante OTP (Ley 1581) ⭐ | Michael + Iván + Andrés | ✅ Done |
| HU-04 | — | Revocación del Acceso de un Padre de Familia | Michael | ✅ Done |
| HU-05 | T-05.x | Registro de Alerta en Módulo SED ⭐ | Iván + Michael + Andrés | ✅ Done |
| HU-09 | T-09.x | Registrar Intervención en Bitácora de Seguimiento | Iván + Andrés + Michael | ✅ Done |
| HU-14 | T-14.x | Consultar el Historial 360 de un Estudiante | Andrés + Michael | ✅ Done |

### Sprint 2 — Backend completo, frontend pendiente 🔄

| Ref | HU | Historia | Responsable | Estado Taiga | Backend | Frontend |
|---|---|---|---|---|---|---|
| HU-03 | T-03.x | Confirmación Activa de Vigencia de Grupo | Andrés + Michael | ✅ Done | ✅ | ✅ |
| HU-06 | T-06.x | Checklist SED Obligatorio (tiempo/modo/lugar) | Michael + Iván + Andrés | ✅ Done | ✅ | ✅ Andrés (T#40) |
| HU-07 | T-07.x | Triage Automático de Criticidad por el Sistema | Michael + Andrés | ✅ Done | ✅ | ✅ Andrés (T#42) |
| HU-08 | T-08.x | Visto Bueno del Coordinador para Despacho Externo | Michael + Iván + Andrés | ✅ Done | ✅ mergeado | ⏳\✅ Andrés (T#46) |
| HU-10 | T-10.x | Escalamiento Automático de Alerta No Atendida _(ADR-001)_ | Michael + Iván + Andrés | ✅ Done | ✅ | ✅ Andrés (T#51) |
| HU-11 | T-11.x | Traspaso de Responsabilidad (Hand-off) de un Caso | Michael + Iván + Andrés | ✅ Done | ✅ | ✅ PR #33 Andrés |
| HU-12 | — | Carga Masiva de Datos Académicos (CSV Completo) | Iván + Michael | ✅ Done | ✅ | — |
| HU-13 | T-13.x | Carga Incremental de Novedades de Matrícula (Delta-CSV) | Michael + Iván + Andrés | ✅ Done | ✅ | ⏳ Andrés (T#60) |
| HU-15 | — | Recuperación de Contraseña (OPC Token SHA-256) | Iván | ✅ Done | ✅ | ✅ |

> **Pendiente:** frontend de Andrés (T#40, T#42, T#46, T#51, T#60) y merge de PR #33 (T#56 hand-off UI). El backend de **todas las 15 HUs** está completo y testeado.

### PRs

| PR | Autor | Descripción | Estado |
|---|---|---|---|
| [#21](https://github.com/J04NONE/alerta-temprana-360/pull/21) | Iván | HU-08: Log ALERTA_VALIDADA + hash SHA-256 no-repudiación | ✅ Aprobado y mergeado |
| [#33](https://github.com/J04NONE/alerta-temprana-360/pull/33) | Andrés | HU-11: Pantalla Traspaso de Responsabilidad + API | ✅ En revisión |

---

### Cobertura de Tests

```
tests/hu01/   — 19 tests  ✅ PASSED
tests/hu02/   — 11 tests  ✅ PASSED
tests/hu03/   — 17 tests  ✅ PASSED
tests/hu04/   —  9 tests  ✅ PASSED
tests/hu05/   — 29 tests  ✅ PASSED
tests/hu06/   — 18 tests  ✅ PASSED
tests/hu07/   —  8 tests  ✅ PASSED
tests/hu08/   —  9 tests  ✅ PASSED
tests/hu09/   — 23 tests  ✅ PASSED
tests/hu10/   — 12 tests  ✅ PASSED
tests/hu11/   — 16 tests  ✅ PASSED
tests/hu12/   — 18 tests  ✅ PASSED
tests/hu13/   — 27 tests  ✅ PASSED
tests/hu14/   —  7 tests  ✅ PASSED
tests/hu15/   — 11 tests  ✅ PASSED
─────────────────────────────────────
TOTAL         — 234 tests ✅ PASSED
```

> **Ejecutar:** `DATABASE_URL=sqlite:///test.db python -m pytest tests/ -q`
> **Fuente Taiga:** [Alerta Temprana 360](https://tree.taiga.io/project/j04none-alerta-temprana-360)

---

## Stack Tecnológico

| Capa | Tecnología | Versión | Justificación |
|---|---|---|---|
| **Backend** | Django + DRF | **6.0** | CSP nativo (XSS), Python 3.12+ |
| **Base de Datos** | PostgreSQL (Neon) | 15+ | Serverless, branching por PR |
| **Auth** | JWT (SimpleJWT) + OTP SHA-256 | — | Ley 1581 Habeas Data |
| **Escalamiento** | Django Management Command + Railway Cron Job | — | **Sin Celery** (ADR-001) |
| **Infraestructura** | Railway (PaaS) | — | Auto-scaling, Cron nativo |
| **Estándar de Requisitos** | ISO/IEC/IEEE 29148:2018 | — | Trazabilidad de requisitos |

### Decisión de Diseño: Sin Celery (ADR-001)

El escalamiento automático de alertas (HU-10) se implementó mediante un **Django Management Command** en lugar de Celery Beat + Redis. Esta decisión (ADR-001) se tomó porque:

- Celery no estaba instalado y requiere Redis (infraestructura adicional con costo en Railway)
- El volumen actual de alertas no justifica una cola de tareas asíncrona
- Un Management Command nativo de Django cumple exactamente los mismos criterios de aceptación

> **Umbral de migración:** Si alertas activas > 1,000 por ciclo de 30 min o granularidad < 5 min. Ver `docs/documents_proyect/11_decisiones_arquitectura.md`.

### Por qué Django 6.0

Django 6.0 introduce **CSP nativo** — crítico para AT360 porque el sistema expone datos de menores de edad bajo Ley 1581.

---

## Arquitectura Hexagonal (Ports & Adapters)

AT360 sigue **Arquitectura Hexagonal** estricta con **Zero-Django Policy** en las capas internas:

```
at360/
├── domain/          ← Dataclasses puros. CERO dependencias externas.
│   ├── usuario.py        → Usuario, NivelAcceso, RolUsuario
│   ├── alerta.py         → Alerta, MODULOS_VALIDOS, TRIAGE_MAP, ESTADOS_VALIDOS
│   ├── seguimiento.py    → Seguimiento, TIPOS_INTERVENCION
│   ├── vinculo.py        → TokenOTP, VinculoPadreEstudiante
│   ├── grupo.py          → GrupoAsignacion, semaforo(), DIAS_VIGENCIA
│   ├── dato_academico.py → DatoAcademico, indicadores de riesgo indirecto
│   ├── handoff.py        → TraspasoResponsabilidad, HORAS_EXPIRACION
│   └── recuperar_contrasena.py → token OPC SHA-256 para password reset
│
├── ports/           ← Contratos ABC. Solo tipos de dominio.
│   └── repositories.py → IUsuarioRepository, IVinculoRepository,
│                          IAlertaRepository, IAuditoriaRepository,
│                          ISeguimientoRepository, IGrupoRepository,
│                          ITraspasoRepository, IDatoAcademicoRepository
│
├── application/     ← Use Cases y Commands. Python puro, sin Django.
│   ├── commands/    → GenerarOTPCommand, VincularPadreCommand,
│   │                  RevocarAccesoCommand, RecuperarContrasenaCommand
│   └── use_cases/  → RegistrarAlertaUseCase, RegistrarSeguimientoUseCase,
│                      ConfirmarGrupoUseCase, CargarDatosMasivosUseCase,
│                      CargarDeltaCSVUseCase, TraspasoResponsabilidadUseCase,
│                      EscalarAlertasUseCase, RegistrarLogValidacionUseCase*
│
└── adapters/
    ├── db/          ← ORM Django, migraciones, repos concretos.
    │   ├── usuarios/   → UsuarioORM, LogAuditoriaORM, OpcTokenResetORM
    │   ├── alertas/    → AlertaORM (+ checklist_sed, ultimo_seguimiento_en)
    │   ├── grupos/     → GrupoAsignacionORM
    │   ├── traspasos/  → TraspasoResponsabilidadORM
    │   ├── datos/      → DatoAcademicoORM, ImportacionLogORM
    │   └── seguimientos/ → SeguimientoORM
    │
    ├── api/         ← DRF Views, Serializers, URLs.
    └── web/         ← Vistas HTML (Andrés).
```

> `*` `RegistrarLogValidacionUseCase` — mergeado en main (PR #21).

**Regla de dependencias:** `adapters → application → ports → domain`

---

## API Endpoints Implementados

| Método | Endpoint | Rol requerido | HU |
|---|---|---|---|
| `POST` | `/api/v1/usuarios/` | Admin TI | HU-01 |
| `GET`  | `/api/v1/usuarios/docentes/` | Admin TI / Coordinador | HU-01 |
| `POST` | `/api/v1/vinculos/generar-otp/` | Admin TI | HU-02 |
| `POST` | `/api/v1/vinculos/registro-padre/` | Público (OTP auth) | HU-02 |
| `PATCH`| `/api/v1/vinculos/revocar/<padre_id>/` | Coordinador (≥ N3) | HU-04 |
| `POST` | `/api/v1/alertas/registrar/` | Docente / Coordinador | HU-05 |
| `GET`  | `/api/v1/alertas/` | Docente / Coordinador+ | HU-05 |
| `GET`  | `/api/v1/alertas/<id>/` | Docente (propio) / Coordinador+ | HU-05 |
| `POST` | `/api/v1/alertas/<id>/remitir/` | Coordinador+ | HU-05 |
| `POST` | `/api/v1/alertas/<id>/validar/` | Coordinador (+ PIN) | HU-08 |
| `POST` | `/api/v1/seguimientos/` | Docente / Coordinador | HU-09 |
| `GET`  | `/api/v1/grupo/` | Docente | HU-03 |
| `POST` | `/api/v1/grupo/confirmar/` | Docente | HU-03 |
| `POST` | `/api/v1/grupo/remover/<estudiante_id>/` | Docente | HU-03/11 |
| `POST` | `/api/v1/traspasos/` | Docente | HU-11 |
| `GET`  | `/api/v1/traspasos/pendientes/` | Docente | HU-11 |
| `PATCH`| `/api/v1/traspasos/<id>/aceptar/` | Docente receptor | HU-11 |
| `PATCH`| `/api/v1/traspasos/<id>/rechazar/` | Docente receptor | HU-11 |
| `POST` | `/api/v1/datos/carga-masiva/` | Admin TI / Coordinador | HU-12 |
| `POST` | `/api/v1/datos/delta/` | Admin TI / Coordinador | HU-13 |
| `GET`  | `/api/v1/historial/<estudiante_id>/historial/` | Coordinador / Rector / Docente | HU-14 |
| `GET`  | `/api/v1/auditoria/logs/` | Coordinador+ | HU-01 |
| `POST` | `/api/v1/password_reset/request/` | Público | HU-15 |
| `POST` | `/api/v1/password_reset/confirm/` | Público (OPC Token) | HU-15 |
| —      | `python manage.py check_escalamientos` | Cron Railway (`*/30 * * * *`) | HU-10 |


---

## Cómo ejecutar los tests

```bash
# Activar entorno virtual
.venv\Scripts\Activate.ps1   # Windows PowerShell

# Tests con SQLite local (rápido, sin Neon)
DATABASE_URL=sqlite:///test.db python -m pytest tests/ -q

# Una HU específica
DATABASE_URL=sqlite:///test.db python -m pytest tests/hu05/ -v

# Tests de dominio puro (sin BD, instantáneos)
python -m pytest tests/hu05/test_domain_alerta.py tests/hu06/ tests/hu13/ -q
```

---

## Trabajo del Equipo

### Michael (Joan Michael Murillo Saenz) — Scrum Master + Backend Lead
- Arquitectura hexagonal, Zero-Django Policy, pytest SQLite runner
- **Sprint 1:** HU-01, HU-02, HU-04, HU-05 (implementación completa backend + tests)
- **Sprint 2:** HU-06 checklist SED, HU-07 triage, HU-08 T-08.1 endpoint validar, HU-10 campo `ultimo_seguimiento_en`, HU-11 validación retiro + hand-off, HU-13 notificación Coordinador Delta-CSV
- **QA:** T#33 (HU-05), T#35 (HU-09), T#41 (HU-06), T#47 (HU-08), T#52 (HU-10), T#57 (HU-11), T#61 (HU-13)
- Endpoints P-12: `GET /alertas/<id>/` y `POST /alertas/<id>/remitir/`
- GUIA_ARQUITECTURA_HEXAGONAL.md, resúmenes académicos por HU

### Iván (ivelasco31) — Backend Specialist
- **Sprint 1:** HU-09 Bitácora de Seguimiento, HU-10 Management Command check_escalamientos
- **Sprint 2:** HU-12 Carga Masiva CSV, HU-13 Delta-CSV, HU-15 Password Reset + OPC Token SHA-256, HU-08 T-08.2 Log ALERTA_VALIDADA (PR #21)
- Migraciones: 0003 checklist_sed, 0004 ultimo_seguimiento_en, OpcTokenResetORM

### Andrés (Andrés Banderas Díaz) — Frontend / UI
- `templates/` completo: base layout, sidebar, login, dashboard
- HU-03 confirmación grupo: `grupo_confirmacion.html` + `grupo_confirmacion.js`
- HU-12/HU-13 importaciones: `importaciones.html` + `importaciones.js`
- HU-14 historial 360: Vista perfil estudiante
- HU-09 vista formulario seguimiento
- HU-11 mano-off UI: PR #33 abierto (`traspaso.html` + `traspaso.js`)

---

## Módulos SED y Triage Automático

| Código | Módulo | Nivel de Riesgo |
|---|---|---|
| MOD-01 | Abuso y Violencia | **Crítico** 🔴 |
| MOD-02 | Accidentalidad Escolar | Alto 🟠 |
| MOD-03 | Conducta Suicida | **Crítico** 🔴 |
| MOD-04 | Consumo de SPA | Alto 🟠 |
| MOD-05 | Maternidad/Paternidad Tempranas | Medio 🟡 |
| MOD-06 | Trastornos de Aprendizaje | Medio 🟡 |

---

## Documentación

| Documento | Descripción |
|---|---|
| [GUIA_ARQUITECTURA_HEXAGONAL.md](docs/documents_proyect/GUIA_ARQUITECTURA_HEXAGONAL.md) | Lectura obligatoria antes de crear un `.py` — Zero-Django Policy |
| [11 — Decisiones de Arquitectura](docs/documents_proyect/11_decisiones_arquitectura.md) | ADR-001 a ADR-007 + deuda técnica DT-01/DT-07 |
| [05 — Especificación de Requisitos](docs/documents_proyect/05_especificacion_requisitos.md) | SRS completo ISO/IEC/IEEE 29148:2018 — RF-01 a RF-11, 49 RB |
| [09 — Sprint Backlog](docs/documents_proyect/09_sprint_backlog.md) | Detalle de tareas Sprint 1 y Sprint 2 |
| [MANUAL_USUARIO.md](docs/MANUAL_USUARIO.md) | Manual para Docentes, Coordinadores, Rectores, Padres |
| [MANUAL_DESPLIEGUE.md](docs/MANUAL_DESPLIEGUE.md) | Guía DevOps: Railway + Neon + GitHub Actions |
| [HU-resúmenes](docs/documents_proyect/) | Decisiones arquitectónicas por HU (HU-01 a HU-14) |
| [SRS Google Docs](https://docs.google.com/document/d/1vA7dhH7DXTi_d-0v0jr2t79DAMseHCNJI1yWbMZgWl0/edit?usp=sharing) | Especificación de Requisitos de Software (versión colaborativa) |

---

*Universidad Antonio Nariño — Ingeniería de Software · Sprint 1 ✅ · Sprint 2 🔄 · 2026-05-21*
