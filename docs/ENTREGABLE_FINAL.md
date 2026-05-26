# Entregable Final — Alerta Temprana 360
**Asignatura:** Gestión de Requisitos
**Sustentación:** Tercer corte — 50% de la nota
**Fecha límite:** Martes 26 de mayo de 2026 — 6:00 PM
**Equipo:** Joan Michael Murillo Sáenz · Iván Corredor · Andrés Banderas Díaz

---

## Índice

1. [Resumen ejecutivo](#1-resumen-ejecutivo)
2. [Enlaces de verificación](#2-enlaces-de-verificación)
3. [Cuentas demo para evaluación](#3-cuentas-demo-para-evaluación)
4. [Manual de Usuario](#4-manual-de-usuario)
5. [Manual de Despliegue](#5-manual-de-despliegue)
6. [Evidencia técnica](#6-evidencia-técnica)
7. [Documentación complementaria](#7-documentación-complementaria)

---

## 1. Resumen Ejecutivo

**Alerta Temprana 360 (AT360)** es un Sistema de Soporte a Decisiones para la Convivencia Escolar, construido sobre el modelo de alertas de la Secretaría de Educación del Distrito (SED) de Bogotá. El sistema gestiona seis módulos críticos de alerta:

- **MOD-01** Abuso y Violencia
- **MOD-02** Accidentalidad Escolar
- **MOD-03** Conducta Suicida
- **MOD-04** Consumo de Sustancias Psicoactivas
- **MOD-05** Maternidad y Paternidad Tempranas
- **MOD-06** Trastornos de Aprendizaje (incluye detección automática de indicadores académicos silenciosos)

### Estado del proyecto al cierre del MVP

| Métrica | Valor |
|---|:---:|
| Historias de Usuario implementadas | **15 / 15** ✅ |
| Sprints completados | **2 / 2** ✅ |
| Tests automatizados | **234 pasando** ✅ |
| Requisitos Funcionales | **11** documentados (SRS ISO/IEC/IEEE 29148) |
| Requisitos No Funcionales | **6** documentados |
| ADRs (Decisiones de Arquitectura) | **7** registrados |
| Pull Requests mergeados a `main` | **21+** con CI verde |

### Stack tecnológico

| Capa | Tecnología |
|---|---|
| Backend | Django 6.0 + Django REST Framework 3.17 |
| Base de datos | PostgreSQL (Neon) |
| Autenticación | JWT (SimpleJWT) + Token Blacklist |
| Frontend | HTML5 + CSS3 + JavaScript |
| Hosting | Railway (Web + Cron Job) |
| CI/CD | GitHub Actions (3 jobs) |
| Gestión ágil | Taiga |
| Repositorio | GitHub |

---

## 2. Enlaces de Verificación

| Recurso | URL |
|---|---|
| **Video sustentación (≤ 10 min)** | *[Insertar link de YouTube no listado o Google Drive público antes de enviar]* |
| **Aplicación en producción** | `https://alerta-temprana-360.up.railway.app/` |
| **Login directo** | `https://alerta-temprana-360.up.railway.app/auth/login/` |
| **Repositorio GitHub** | `https://github.com/j04none/alerta-temprana-360` |
| **Tablero Taiga** | `https://tree.taiga.io/project/j04none-alerta-temprana-360/` |

> **Verificación previa al envío:** Abrir todos los enlaces en navegador incógnito para confirmar que son accesibles sin restricciones.

---

## 3. Cuentas Demo para Evaluación

> **Contraseña común a todas las cuentas demo:** `Demo1234!`
> Estas cuentas fueron creadas por el script `scripts/seed_demo.py` y son **exclusivamente para evaluación académica**. No contienen datos reales de menores.

### Cuentas por nivel de acceso

| Rol | Usuario (email) | Nivel | ¿Qué puede ver y hacer? |
|---|---|:---:|---|
| **Administrador TI** | `admin@ied.co` | **N5** | Gestión técnica, logs de auditoría, registro de docentes, cargas masivas CSV |
| **Rector** | `rector@ied.co` | **N4** | Reportes estadísticos de la sede, métricas globales, supervisión de cargas Delta-CSV |
| **Coordinador de Convivencia** ⭐ | `coordinador@ied.co` | **N3** | **Cuenta recomendada para evaluación principal** — visibilidad completa de alertas, firma digital (HU-08), historial 360, revocación de vínculos |
| **Docente** | `docente@ied.co` | **N2** | Registrar alertas, completar checklist SED, confirmar grupo, bitácora de seguimiento |
| **Docente secundario** | `carlito@ied.co` | **N2** | Útil para probar el flujo de Hand-off (HU-11) entre docentes |
| **Estudiante** | `est@ied.co` | **N1** | Consultar su propio historial de alertas |
| **Estudiante 2** | `est2@ied.co` | **N1** | Cuenta secundaria con alerta cerrada para probar historial |
| **Padre de Familia** | `padre@mail.com` | **N1** | Consultar alertas del estudiante vinculado |

### Recorrido sugerido para el profesor

Para verificar **funcionalidad, navegación, estructura y coherencia** en menos de 15 minutos, sugerimos este recorrido:

1. **Login como Coordinador** (`coordinador@ied.co`) → ver dashboard con alertas pre-cargadas (MOD-01 crítica, MOD-02 alta, MOD-05 en seguimiento).
2. Abrir una alerta crítica → **firmar digitalmente con el PIN** (la contraseña `Demo1234!`) — esto demuestra HU-08, RF-10 y el hash SHA-256 de no-repudiación.
3. Ver el **Historial 360** de un estudiante (HU-14) — la respuesta directa al punto de dolor de fragmentación.
4. Cerrar sesión, **iniciar sesión como Docente** (`docente@ied.co`) → ver el dashboard con semáforo (HU-03) y la lista de alertas.
5. **Registrar una nueva alerta** (HU-05) → completar el checklist SED obligatorio (HU-06) → ver el triage automático de criticidad (HU-07).
6. Volver al Coordinador → ver la nueva alerta llegando para validación.

### Datos pre-cargados disponibles

Para que el profesor no parta de un sistema vacío, ya están cargadas:

- **3 alertas activas** en distintos módulos y niveles de riesgo
- **1 alerta cerrada** (para probar el historial)
- **1 seguimiento** registrado en bitácora
- **1 escalamiento automático** ya generado en el log de auditoría
- **2 grupos** asignados al docente principal
- **1 vínculo padre-estudiante** activo
- **2 cargas masivas CSV** registradas en el log de importación

---

## 4. Manual de Usuario

### 4.1 ¿Qué es Alerta Temprana 360?

AT360 es un sistema diseñado para que las instituciones educativas de Bogotá puedan **gestionar, dar seguimiento y escalar** situaciones que vulneran los derechos de los NNA, en cumplimiento de la **Ley 1620 de 2013** y los lineamientos de la **SED**.

### 4.2 Marco legal aplicable

| Norma | Propósito |
|---|---|
| **Ley 1620 de 2013** | Sistema Nacional de Convivencia Escolar |
| **Ley 1581 de 2012** | Protección de datos personales (Habeas Data) |
| **Decreto 1965 de 2013** | Reglamenta la Ley 1620 — Ruta de Atención Integral |

### 4.3 Roles del sistema

| Rol | Nivel | ¿Qué puede hacer? |
|---|:---:|---|
| Estudiante | N1 | Consulta su propio historial |
| Padre de Familia | N1 | Consulta alertas de su hijo vinculado |
| Docente | N2 | Registra alertas y seguimientos de su grupo |
| Coordinador de Convivencia | N3 | Supervisa, aprueba y firma alertas críticas |
| Rector / Admin Institución | N4 | Reportes estadísticos y auditoría |
| Administrador de Sistema | N5 | Gestión técnica y logs |

> Un Docente solo ve alertas de los estudiantes de su grupo. Un Coordinador ve todas las alertas de su sede.

### 4.4 Flujo de trabajo de una alerta

**Paso 1 — Registro de alerta (Docente):** El docente identifica una situación, selecciona el módulo SED (MOD-01 a MOD-06), describe el incidente y registra al estudiante afectado.

**Paso 2 — Checklist SED obligatorio:** El sistema obliga a completar **Modo, Tiempo, Lugar y Acciones Inmediatas** antes de continuar. Esto cumple la primera capa del RF-10.

**Paso 3 — Triage automático de criticidad:** El sistema clasifica automáticamente la criticidad. Por ejemplo, MOD-03 (Conducta Suicida) siempre se clasifica como **CRÍTICA**, sin intervención del docente.

**Paso 4 — Visto bueno del Coordinador (firma digital):** Las alertas críticas no salen del sistema hasta que el Coordinador firme digitalmente con su PIN. El sistema genera un hash SHA-256 inalterable como evidencia legal de la aprobación (cumplimiento Ley 1581).

**Paso 5 — Bitácora de seguimiento:** Cada intervención (llamada, remisión, reunión) queda registrada con timestamp del servidor. El historial es **inmutable**.

**Paso 6 — Escalamiento automático:** Si una alerta crítica no recibe seguimiento en 24 horas, el sistema la escala al nivel jerárquico superior. Esto corre cada 30 minutos vía Cron Job de Railway.

| Criticidad | Sin seguimiento después de | Escala a |
|:---:|:---:|:---:|
| Alta | 24 horas | Coordinador |
| Media | 48 horas | Coordinador |
| Baja | 72 horas | Coordinador |

**Paso 7 — Traspaso de responsabilidad (Hand-off):** Si un docente es trasladado, puede transferir formalmente sus estudiantes con alertas activas a otro docente. El receptor debe aceptar explícitamente.

### 4.5 Dashboard del docente — Semáforo de Grupo (HU-03)

Cada 15 días el docente debe **confirmar activamente** que su grupo de estudiantes sigue siendo vigente. Esto cumple el principio de **Privilegios Residuales** de la Ley 1581.

| Color | Significado |
|:---:|---|
| 🟢 Verde | Grupo confirmado — todo en orden |
| 🟡 Amarillo | Novedad detectada en carga Delta-CSV |
| 🔴 Rojo | Confirmación vencida — acceso a detalles bloqueado |

### 4.6 Historial 360 del estudiante (HU-14)

Vista consolidada que muestra en una sola pantalla:
- Todas las alertas registradas (activas y cerradas)
- Seguimientos por cada alerta
- Escalamientos ocurridos
- Traspasos de responsabilidad

### 4.7 Vinculación de padres mediante token OTP (HU-02)

Para cumplir la Ley 1581 sin interoperabilidad con la Registraduría:

1. La institución genera un **token SHA-256 de un solo uso, válido 72 horas**.
2. Imprime la URL con el token en una ficha física.
3. La entrega al padre en la reunión presencial.
4. El padre escanea el código y queda vinculado al estudiante.
5. El token se invalida automáticamente al primer uso.

### 4.8 Recomendaciones de seguridad

- No compartir contraseñas con otros docentes
- Cerrar sesión al terminar la jornada
- Reportar accesos no autorizados al Administrador
- No fotografiar pantallas con datos sensibles de estudiantes

### 4.9 Preguntas frecuentes

| Pregunta | Respuesta |
|---|---|
| ¿Olvidé mi contraseña? | Contactar al Administrador del Sistema |
| ¿Puedo modificar una alerta ya registrada? | No. Registrar un seguimiento explicando la corrección. |
| ¿Cómo retiro un estudiante con alertas activas? | Iniciar un **Traspaso de Responsabilidad** primero |
| ¿Puedo usar el sistema desde el celular? | Sí, el sistema responde a dispositivos móviles |

---

## 5. Manual de Despliegue

### 5.1 Arquitectura de despliegue

```
        GitHub Repository
              │ git push origin main
              ▼
        ┌────────────────────────────────┐
        │  GitHub Actions (CI/CD)        │
        │  - domain-tests                │
        │  - integration-tests           │
        │  - deploy (solo en main)       │
        └────────────────┬───────────────┘
                         │
                         ▼
        ┌────────────────────────────────┐
        │  Railway                        │
        │  ┌──────────────────────┐      │
        │  │ Web — Gunicorn       │      │
        │  │ config.wsgi:app      │      │
        │  └──────────────────────┘      │
        │  ┌──────────────────────┐      │
        │  │ Cron Job c/30 min    │      │
        │  │ check_escalamientos  │      │
        │  └──────────────────────┘      │
        └────────────────┬───────────────┘
                         │ DATABASE_URL
                         ▼
        ┌────────────────────────────────┐
        │  Neon — PostgreSQL              │
        └────────────────────────────────┘
```

### 5.2 Pre-requisitos

- Cuenta en **GitHub** con el repositorio clonado
- Cuenta en **Railway** (plan gratuito mínimo)
- Cuenta en **Neon** (plan gratuito, 0.5 GB)
- **Python 3.11+** y `pip`
- Dependencias clave: `django==6.0.5`, `djangorestframework`, `djangorestframework-simplejwt`, `psycopg2-binary`, `gunicorn`, `django-cors-headers`

### 5.3 Configuración de Neon (base de datos)

1. Ingresar a `console.neon.tech` y crear un proyecto nuevo. La base por defecto se llama `neondb`.
2. Copiar la **Connection String** que ofrece Neon:
   ```
   postgresql://usuario:contraseña@ep-xxx.us-east-2.aws.neon.tech/neondb?sslmode=require
   ```
3. Las migraciones se ejecutan automáticamente en el deploy de Railway. Para ejecutar manualmente desde una máquina local:
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

### 5.4 Configuración de Railway

1. En `railway.app`, **New Project** → **Deploy from GitHub repo** → seleccionar el repositorio.
2. **Variables de entorno** (Settings → Variables):

| Variable | Valor |
|---|---|
| `DATABASE_URL` | Connection String de Neon |
| `SECRET_KEY` | Generar con `python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'` |
| `DEBUG` | `False` |
| `DJANGO_SETTINGS_MODULE` | `config.settings` |
| `ALLOWED_HOSTS` | `.railway.app,localhost` |

3. **Build Command** (automático en Railway):
   ```
   python manage.py collectstatic --noinput && python manage.py migrate
   ```

4. **Start Command** (definido en `Procfile`):
   ```
   gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120
   ```

### 5.5 Cron Job — Escalamiento automático (HU-10)

1. En Railway, agregar un **Cron Job** con:
   - **Command:** `python manage.py check_escalamientos`
   - **Schedule:** `*/30 * * * *` (cada 30 minutos)

El comando es **idempotente** — verifica `LogAuditoriaORM` antes de procesar, evitando doble escalamiento. Decisión documentada en **ADR-001**: se descartó Celery + Redis por costo y complejidad innecesarios para el volumen del MVP.

### 5.6 Pipeline CI/CD — GitHub Actions

El archivo `.github/workflows/ci.yml` define 3 jobs:

| Job | Qué ejecuta | Cuándo corre |
|---|---|:---:|
| `domain-tests` | Tests puros con `python -m unittest discover tests/` (sin Django, sin BD) | Cada push |
| `integration-tests` | Tests de API con `python manage.py test` sobre SQLite en memoria | Cada push |
| `deploy` | Dispara redeploy de Railway | Solo en `main` |

El job `deploy` depende de que pasen los dos anteriores. Si cualquier test falla, no se despliega.

### 5.7 Carga de datos demo

Para poblar la base con las cuentas demo de la sección 3 de este documento:

```bash
# Local
python scripts/seed_demo.py

# En Railway (vía CLI o consola del servicio)
railway run python scripts/seed_demo.py
```

El script crea las 8 cuentas demo, 4 alertas en distintos estados, 2 grupos asignados, 1 vínculo padre-estudiante, y 2 cargas masivas CSV en el log.

### 5.8 Verificación post-deploy

| Check | Comando / URL |
|---|---|
| Aplicación responde | Abrir `https://alerta-temprana-360.up.railway.app/` |
| Login funciona | Ingresar con `coordinador@ied.co` / `Demo1234!` |
| Cron job activo | Railway → Cron Job → ver última ejecución exitosa |
| Tests pasando en CI | GitHub → pestaña **Actions** → último workflow verde |
| Base de datos accesible | Neon Console → ver tablas con datos demo |

### 5.9 Resolución de problemas comunes

| Problema | Causa probable | Solución |
|---|---|---|
| `column XXX does not exist` en logs | Migración no aplicada en Neon | `railway run python manage.py migrate` |
| `401 Unauthorized` en API | Token JWT expirado | Re-loguearse — JWT dura 8 horas |
| `503 Service Unavailable` | Worker saturado (Railway Hobby) | Esperar o escalar a Railway Pro |
| Login falla con credenciales correctas | Cuenta no fue creada por `seed_demo.py` | Re-ejecutar el script de seed |

---

## 6. Evidencia Técnica

### 6.1 Trazabilidad RF ⟷ HU ⟷ Código ⟷ Tests

| RF | Nombre | HU | Tests | Estado |
|:---:|---|:---:|:---:|:---:|
| RF-01 | Gestión de Acceso y Roles | HU-01, HU-02, HU-04 | 11 (HU-04) | ✅ |
| RF-02 | Registro de Alertas SED | HU-05 | 16 | ✅ |
| RF-03 | Detección de Indicadores | HU-12 | 18 | ✅ |
| RF-05 | Bitácora de Seguimiento | HU-09 | 19 | ✅ |
| RF-06 | Carga Masiva CSV | HU-12, HU-13 | 18 + 21 | ✅ |
| RF-07 | Escalamiento Automático | HU-10 | 20 | ✅ |
| RF-08 | Dashboard y Visibilidad | HU-07, HU-14 | 13 + 9 | ✅ |
| RF-09 | Gestión de Vínculos | HU-11 | 16 | ✅ |
| RF-10 | Validación Multinivel | HU-06, HU-08 | 18 + 9 | ✅ |
| RF-11 | Confirmación de Vigencia | HU-03, HU-13 | 17 + 3 | ✅ |

**Total verificable:** 11 RF · 15 HUs · 234 tests pasando · 0 fallidos · 2 sprints cerrados.

### 6.2 Decisiones de Arquitectura (ADRs)

| ADR | Decisión |
|:---:|---|
| ADR-001 | Sin Celery — escalamiento con Management Command + Railway Cron |
| ADR-002 | Arquitectura Hexagonal (Ports & Adapters) |
| ADR-003 | RBAC con roles fijos + RLS en base de datos |
| ADR-004 | JWT con blacklist en PostgreSQL (sin Redis) |
| ADR-005 | OTP SHA-256 para vinculación de padres (sin Registraduría) |
| ADR-006 | Carga CSV completa + Delta-CSV incremental (sin SIAU) |
| ADR-007 | Firma digital del Coordinador con hash SHA-256 (no-repudiación) |

### 6.3 Cumplimiento de Requisitos No Funcionales

| RNF | Estado | Evidencia |
|:---:|:---:|---|
| **RNF-02** Disponibilidad 99.5% | ✅ | Railway uptime medible — app activa 24/7 |
| **RNF-03** Seguridad / Aislamiento (RLS) | ✅ | RLS implementado, JWT blacklist en PostgreSQL, **234 tests** |
| **RNF-05** Usabilidad — 10 seg en dashboard | ✅ | Dashboard Coordinador prioriza MOD-01 y MOD-03 |
| **RNF-06** Resiliencia notificaciones | ⏳ | Stub implementado, push fallback como deuda técnica |
| **RNF-01** 500ms con 10.000 usuarios | ⚠️ | **Diseño lo soporta** (hexagonal sin estado), **infraestructura no** — Railway Hobby tier limita a ~500 usuarios reales. Plan de validación: k6 local con gunicorn 4 workers, o Railway Pro con réplicas. |
| **RNF-04** Elasticidad | ⏳ | Railway provee escalamiento horizontal en plan Pro |

---

## 7. Documentación Complementaria

Todos estos archivos están en el repositorio GitHub bajo la carpeta `docs/`:

| Documento | Ubicación |
|---|---|
| Descripción del problema | `docs/documents_proyect/01_descripcion_problema.md` |
| Matriz de actores | `docs/documents_proyect/02_matriz_actores.md` |
| Matriz de requisitos (RF + RNF + RE) | `docs/documents_proyect/03_matriz_requisitos.md` |
| Estrategia técnica | `docs/documents_proyect/04_estrategia_tecnica.md` |
| **SRS — Especificación de Requisitos (ISO/IEC/IEEE 29148)** | `docs/documents_proyect/05_especificacion_requisitos.md` |
| Historias de Usuario completas | `docs/documents_proyect/06_historias_usuario.md` |
| **Diagramas UML — Casos de Uso** | `docs/documents_proyect/07_diagramas_uml.md` |
| Product Backlog (MoSCoW) | `docs/documents_proyect/08_product_backlog.md` |
| Sprint Backlog (Sprint 1 y 2) | `docs/documents_proyect/09_sprint_backlog.md` |
| Inventario de pantallas | `docs/documents_proyect/10_inventario_pantallas.md` |
| **ADRs — Decisiones de Arquitectura** | `docs/documents_proyect/11_decisiones_arquitectura.md` |
| Resúmenes académicos por HU (HU-01 a HU-15) | `docs/documents_proyect/HU-XX_resumen_academico.md` |
| **Matriz de Trazabilidad** | `docs/MATRIZ_TRAZABILIDAD.md` |
| Manual de Usuario | `docs/MANUAL_USUARIO.md` |
| Manual de Despliegue | `docs/MANUAL_DESPLIEGUE.md` |
| **Guion de la sustentación en video** | `docs/GUION_PRESENTACION_10MIN.md` |

---

## Integrantes del equipo

| Integrante | Rol en el equipo |
|---|---|
| **Joan Michael Murillo Sáenz** | Scrum Master · Líder de ingeniería de requisitos · Backend |
| **Iván Corredor** | Desarrollo backend · Implementación HU-08 (firma digital) · Tests |
| **Andrés Banderas Díaz** | Diseñador de solución · Frontend · UI/UX |

---

*Documento generado el 2026-05-25.*
*Sistema en producción: `https://alerta-temprana-360.up.railway.app/`*
*Estándar de referencia: ISO/IEC/IEEE 29148:2018 — Ingeniería de Requisitos.*
*Cumplimiento legal: Ley 1581 de 2012 · Ley 1620 de 2013 · Decreto 1965 de 2013.*
