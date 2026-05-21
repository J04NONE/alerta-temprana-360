# Alerta Temprana 360

Sistema de Soporte a Decisiones (DSS) para la detección proactiva de riesgo estudiantil en instituciones educativas colombianas. Implementa el protocolo SED con 6 módulos de riesgo y flujo completo de atención institucional.

---

## Estado del Proyecto

### Sprint 1 (96 SP)

| Ref | HU | Historia | Responsable | Estado Taiga |
|---|---|---|---|---|
| 4 | HU-01 | Registro de Docente por el Administrador | Michael | ✅ Ready for test |
| 5 | HU-02 | Vinculación de Padre mediante OTP (Ley 1581) ⭐ | Michael | ✅ Ready for test |
| 7 | HU-04 | Revocación del Acceso de un Padre de Familia | Michael | ✅ Ready for test |
| 8 | HU-05 | Registro de Alerta en Módulo SED ⭐ | Michael | ✅ Ready for test |
| 12 | HU-09 | Registrar Intervención en Bitácora de Seguimiento | Iván | ✅ Ready for test |
| 13 | HU-10 | Escalamiento Automático de Alerta No Atendida _(Sin Celery — ver ADR-001)_ | Iván | ✅ Ready for test |
| 17 | HU-14 | Consultar el Historial 360 de un Estudiante | Andrés | ✅ Ready for test |

### Sprint 2 (144 SP)

| Ref | HU | Historia | Responsable | Estado Taiga |
|---|---|---|---|---|
| 6 | HU-03 | Confirmación Activa de Vigencia de Grupo | Andrés | 📋 New |
| 9 | HU-06 | Checklist SED Obligatorio (tiempo/modo/lugar) | Michael | 📋 New |
| 10 | HU-07 | Triage Automático de Criticidad por el Sistema | Michael | 📋 New |
| 11 | HU-08 | Visto Bueno del Coordinador para Despacho Externo | Michael | 📋 New |
| 14 | HU-11 | Traspaso de Responsabilidad (Hand-off) de un Caso | Michael | 📋 New |
| 15 | HU-12 | Carga Masiva de Datos Académicos (CSV Completo) | Iván | 📋 New |
| 16 | HU-13 | Carga Incremental de Novedades de Matrícula (Delta-CSV) | Iván | 📋 New |

### Cobertura de Tests

```
tests/hu01/   — 7 tests   ✅ PASSED
tests/hu02/   — 6 tests   ✅ PASSED
tests/hu04/   — 11 tests  ✅ PASSED
tests/hu05/   — 16 tests  ✅ PASSED (1 skip — bloqueado hasta HU-12)
tests/hu09/   — 2 archivos ✅ PASSED
tests/hu10/   — 12 tests   ✅ PASSED (incluye idempotencia)
tests/hu14/   — 4 tests    ✅ PASSED
```

> **Fuente:** Taiga — [Alerta Temprana 360](https://tree.taiga.io/project/j04none-alerta-temprana-360)

---

## Stack Tecnológico

| Capa | Tecnología | Versión | Justificación |
|---|---|---|---|
| **Backend** | Django + DRF | **6.0** | CSP nativo (XSS), Python 3.12+ |
| **Base de Datos** | PostgreSQL (Neon) | 15+ | Serverless, branching por PR |
| **Auth** | JWT (SimpleJWT) + OTP SHA-256 | — | Ley 1581 Habeas Data |
| **Infraestructura** | Cloud-native (PaaS) | — | Auto-scaling |
| **Escalamiento** | Django Management Command + Railway Cron Job | — | **Sin Celery** (ADR-001) |
| **Estándar de Requisitos** | ISO/IEC/IEEE 29148:2018 | — | Trazabilidad de requisitos |

### Decisión de Diseño: Sin Celery (ADR-001)

El escalamiento automático de alertas (HU-10) se implementó mediante un **Django Management Command** en lugar de Celery Beat + Redis. Esta decisión (ADR-001) se tomó porque:

- Celery no estaba instalado y requiere Redis (infraestructura adicional con costo en Railway)
- El volumen actual de alertas no justifica una cola de tareas asíncrona
- Un Management Command nativo de Django cumple exactamente los mismos criterios de aceptación

> **Umbral de migración a Celery:** Si el número de alertas activas supera las **1,000 por ciclo de 30 min** o se requiere granularidad de ejecución < 5 min, se recomienda migrar a Celery Beat + Redis. Ver `docs/documents_proyect/11_decisiones_arquitectura.md` para el ADR completo.

### Por qué Django 6.0

Django 6.0 introduce **Content Security Policy (CSP) nativo** — crítico para AT360 porque el sistema expone dashboards con datos de menores de edad, donde una vulnerabilidad XSS tendría impacto legal bajo la Ley 1581.

```python
SECURE_CSP = {
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF, CSP.NONCE],  # nonce por request, anti-XSS
}
```

---

## Arquitectura Hexagonal (Ports & Adapters)

AT360 sigue **Arquitectura Hexagonal** estricta con **Zero-Django Policy** en las capas internas:

```
at360/
├── domain/          ← Dataclasses puros. CERO dependencias externas.
│   ├── usuario.py   → Usuario, NivelAcceso, RolUsuario
│   ├── vinculo.py   → TokenOTP, VinculoPadreEstudiante
│   └── alerta.py   → Alerta, MODULOS_VALIDOS, TRIAGE_MAP
│
├── ports/           ← Contratos ABC. Solo tipos de dominio.
│   └── repositories.py → IUsuarioRepository, IVinculoRepository,
│                          IAlertaRepository, IAuditoriaRepository
│
├── application/     ← Use Cases y Commands. Python puro, sin Django.
│   ├── commands/    → GenerarOTPCommand, VincularPadreCommand,
│   │                  RevocarAccesoCommand (CQRS)
│   └── use_cases/  → RegistrarAlertaUseCase
│
└── adapters/
    ├── db/          ← ORM Django, migraciones, repos concretos.
    │   ├── usuarios/  → UsuarioORM, LogAuditoriaORM
    │   ├── vinculos/  → OTPTokenORM, VinculoPadreEstudianteORM
    │   └── alertas/   → AlertaORM
    │
    ├── api/         ← DRF Views, Serializers, URLs.
    │   ├── usuarios/  → POST /api/v1/usuarios/
    │   ├── vinculos/  → POST /api/v1/vinculos/generar-otp/
    │   │                POST /api/v1/vinculos/registro-padre/
    │   │                POST /api/v1/vinculos/revocar/<padre_id>/
    │   └── alertas/   → POST /api/v1/alertas/registrar/
    │
    └── web/         ← Vistas HTML (Andrés).
        ├── login              → /
        ├── teacher_management → /admin/usuarios/
        ├── generate_otp       → /admin/generar-otp/
        ├── parent_registration→ /auth/registro-padre/
        └── alert_registration → /alertas/registrar/
```

**Regla de dependencias:** las flechas solo apuntan hacia adentro.
```
adapters → application → ports → domain
```
`domain` no conoce a nadie. `adapters` implementa `ports` y usa `application`.

---

## API Endpoints Implementados

| Método | Endpoint | Rol requerido | HU |
|---|---|---|---|
| `POST` | `/api/v1/usuarios/` | Admin TI | HU-01 |
| `POST` | `/api/v1/vinculos/generar-otp/` | Admin TI | HU-02 |
| `POST` | `/api/v1/vinculos/registro-padre/` | Público (OTP auth) | HU-02 |
| `POST` | `/api/v1/vinculos/revocar/<padre_id>/` | Coordinador (nivel ≥ 3) | HU-04 |
| `POST` | `/api/v1/alertas/registrar/` | Docente / Coordinador | HU-05 |
| `GET`  | `/api/v1/estudiantes/{id}/historial/` | Coordinador / Rector / Docente | HU-14 |
| `POST` | `/api/token/` | Cualquier usuario | Auth JWT |
| `POST` | `/api/token/refresh/` | Cualquier usuario | Auth JWT |
| — | `python manage.py check_escalamientos` | Cron Railway (`*/30 * * * *`) | HU-10 |

---

## Cómo ejecutar los tests

```bash
# Activar entorno virtual
.venv\Scripts\Activate.ps1   # Windows PowerShell

# Todos los tests (usa NeonTestRunner para evitar errores de teardown)
python manage.py test tests/

# Una HU específica
python manage.py test tests/hu05/

# Tests de dominio puro (sin BD, instantáneos)
python manage.py test tests/hu05/test_domain_alerta
```

> **Nota:** La base de datos de tests es Neon PostgreSQL. Si `test_neondb` ya existe, escribe `yes` para recrearla.

---

## Trabajo del Equipo

### Michael (Joan Michael Murillo Saenz) — Scrum Master + Backend
- Arquitectura hexagonal, Zero-Django Policy, NeonTestRunner
- HU-01, HU-02, HU-04, HU-05, HU-09: implementación completa backend + tests
- GUIA_ARQUITECTURA_HEXAGONAL.md, resúmenes académicos por HU
- Asignado en Sprint 2: HU-06, HU-07, HU-08, HU-11

### Iván (ivelasco31) — Backend Lead / Analista
- HU-09: Bitácora de Seguimiento (completada ✅)
- HU-10: Escalamiento Automático — Management Command + Railway Cron (completada ✅)
- Asignado en Sprint 2: HU-12, HU-13

### Andrés (Andrés Banderas Díaz) — Frontend / UI
- `templates/` completo: base, componentes, login
- T-01.3: Vista gestión de docentes (`/admin/usuarios/`)
- T-02.5: Vista registro de padre con campo OTP (`/auth/registro-padre/`)
- T-05.5: Vista formulario de alerta — selector 6 módulos SED (`/alertas/registrar/`)
- HU-14 en progreso: Historial 360 del Estudiante
- Asignado en Sprint 2: HU-03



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
| [GUIA_ARQUITECTURA_HEXAGONAL.md](docs/documents_proyect/GUIA_ARQUITECTURA_HEXAGONAL.md) | Lectura obligatoria antes de crear un `.py` |
| [HU-01_resumen_academico.md](docs/documents_proyect/HU-01_resumen_academico.md) | Registro de Docente — arquitectura y decisiones |
| [HU-02_resumen_academico.md](docs/documents_proyect/HU-02_resumen_academico.md) | Vinculación OTP — Ley 1581, HMAC/SHA-256 |
| [HU-04_resumen_academico.md](docs/documents_proyect/HU-04_resumen_academico.md) | Revocación — CQRS, RBAC, auditoría |
| [HU-05_resumen_academico.md](docs/documents_proyect/HU-05_resumen_academico.md) | Registro de Alerta — triage automático, Zero-Django |
| [HU-10_resumen_academico.md](docs/documents_proyect/HU-10_resumen_academico.md) | Escalamiento Automático — ADR-001, idempotencia |
| [HU-14_resumen_academico.md](docs/documents_proyect/HU-14_resumen_academico.md) | Historial 360 — RBAC, audit log |
| [04 — Estrategia Técnica](docs/documents_proyect/04_estrategia_tecnica.md) | Elasticidad, CQRS, decisiones de infraestructura |
| [05 — Especificación de Requisitos](docs/documents_proyect/05_especificacion_requisitos.md) | SRS completo (ISO/IEC/IEEE 29148:2018) |
| [11 — Decisiones de Arquitectura](docs/documents_proyect/11_decisiones_arquitectura.md) | ADR-001 (Sin Celery), ADR-004 (Token Blacklist), matriz de trazabilidad |
| [SRS completo (Google Docs)](https://docs.google.com/document/d/1vA7dhH7DXTi_d-0v0jr2t79DAMseHCNJI1yWbMZgWl0/edit?usp=sharing) | Especificación de Requisitos de Software |

---

*Universidad Antonio Nariño — Ingeniería de Software · Sprint 1 y 2 · 2026-05-20*
