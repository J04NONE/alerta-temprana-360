# Release MVP Académico — Alerta Temprana 360

**Versión:** 1.0.0  
**Fecha:** 2026-05-22  
**Commit base:** `1744b6b` (PR #47)  
**Rama:** `release/mvp-academico`

---

## 1. Funcionalidades Incluidas

### Autenticación y Seguridad
| ID | Pantalla | Rol | Estado |
|:---|:---------|:----|:------:|
| P-01 | Login con JWT | Todos | ✅ |
| P-02 | Logout (frontend + server-side POST) | Todos | ✅ |
| P-03 | Recuperación de contraseña | No auth | ✅ |

### Dashboards por Rol
| ID | Pantalla | Rol | Endpoint API |
|:---|:---------|:----|:-------------|
| P-04 | Dashboard Docente | N2 | `GET /api/v1/dashboard/docente/` |
| P-05 | Dashboard Coordinador | N3 | `GET /api/v1/dashboard/coordinador/` |
| P-06 | Dashboard Rector | N4 | `GET /api/v1/dashboard/rector/` |
| P-07 | Dashboard Admin TI | N5 | `GET /api/v1/dashboard/admin/` |

### Gestión de Estudiantes y Alertas
| ID | Pantalla | Rol | Endpoint |
|:---|:---------|:----|:---------|
| P-08 | Listado de estudiantes | N2, N3 | `GET /api/v1/estudiantes/` |
| P-09 | Perfil del estudiante | N2, N3, N4 | — |
| P-10 | Registrar alerta (con checklist SED) | N2, N3 | `POST /api/v1/alertas/` |
| P-11 | Triage automático de criticidad | Sistema | — |
| P-12 | Detalle de alerta + seguimientos | N2, N3, N4 | `GET /api/v1/alertas/{id}/` |
| P-13 | Visto bueno del coordinador (PIN + hash) | N3 | `POST /api/v1/alertas/{id}/validar/` |
| P-14 | Registro de seguimiento (bitácora) | N2, N3 | `POST /api/v1/alertas/{id}/seguimientos/` |
| P-15 | Traspaso de responsabilidad (hand-off) | N2, N3 | `POST /api/v1/traspasos/` |

### Flujos Administrativos
| ID | Pantalla | Rol | Endpoint |
|:---|:---------|:----|:---------|
| P-16 | Confirmación de grupo (semáforo) | N2 | `GET /api/v1/grupo/` |
| P-17 | Carga delta-CSV | N4 | `POST /api/v1/datos/delta/` |
| P-18 | Historial 360 del estudiante | N2, N3, N4, N1 | `GET /api/v1/estudiantes/{id}/historial/` |
| P-19 | Centro de notificaciones | Todos | `GET /api/v1/notificaciones/` |
| P-20 | Gestión de vínculos padres | N3, N5 | OTP + revocación |

### Funcionalidades Transversales
- ✅ RBAC por nivel de acceso (N1-N5)
- ✅ JWT con refresh token
- ✅ CSP (Content Security Policy) con nonces
- ✅ Auditoría de eventos (log de acceso RB-29)
- ✅ Checklist SED obligatorio (RF-10)
- ✅ Triage automático por módulo (RF-10)
- ✅ Escalamiento automático (HU-10, RF-07)
- ✅ Carga masiva CSV con motor de riesgo (RF-03, RF-06)

---

## 2. Roles y Credenciales de Prueba

| Rol | Nivel | Email ejemplo |
|:----|:-----|:--------------|
| Admin TI | N5 | `admin@ied.co` |
| Rector | N4 | `rector@ied.co` |
| Coordinador | N3 | `coordinador@ied.co` |
| Docente | N2 | `docente@ied.co` |
| Padre | N1 | (registro vía OTP) |

> **Nota:** Las credenciales reales dependen de los usuarios creados en la base de datos Neon. No hay seeds automáticos — usar `python manage.py createsuperuser` o el endpoint `POST /api/v1/usuarios/` (solo Admin TI) para poblar.

---

## 3. Comandos de Ejecución

### Local

```bash
# Activar entorno
.venv\Scripts\activate

# Migraciones
python manage.py migrate

# Servidor
python manage.py runserver

# Tests completos
pytest

# Tests rápidos (sin domain)
pytest tests/hu14/ tests/hu05/ tests/hu08/

# Escalamiento automático (cada 30 min en producción)
python manage.py check_escalamientos
```

### Producción (Neon + Railway)

| Variable | Descripción | Default |
|:---------|:------------|:--------|
| `DATABASE_URL` | Neon PostgreSQL | `sqlite:///tmp-build.db` |
| `SECRET_KEY` | Django secret key | `dev-insecure-key-change-in-prod` |
| `DEBUG` | Modo debug | `True` (cambiar a `False` en prod) |
| `ALLOWED_HOSTS` | Hosts permitidos | `localhost,127.0.0.1,.railway.app` |
| `CSRF_TRUSTED_ORIGINS` | Orígenes CSRF | `http://localhost:8000` |
| `EMAIL_BACKEND` | Backend de email | `console.EmailBackend` (console → cambiar a SMTP) |

---

## 4. Smoke Test — Checklist

### Login y Logout
- [ ] Login como cada rol: Admin TI, Rector, Coordinador, Docente
- [ ] Logout desde sidebar y header dropdown
- [ ] Verificar redirección a `/auth/login/`
- [ ] Verificar que localStorage se limpia

### Admin TI (N5)
- [ ] Dashboard admin carga con métricas
- [ ] Crear un docente desde `/admin/usuarios/`
- [ ] Generar OTP para un estudiante

### Docente (N2)
- [ ] Dashboard docente muestra datos
- [ ] Listado de estudiantes solo muestra los asignados
- [ ] Registrar alerta desde `/estudiantes/{id}/alertas/nueva/` (estudiante preseleccionado)
- [ ] Agregar seguimiento a una alerta
- [ ] Confirmar grupo (semáforo)
- [ ] Iniciar hand-off

### Coordinador (N3)
- [ ] Dashboard coordinador con alertas de la sede
- [ ] Aprobar alerta desde `/alertas/{id}/aprobar/` (checklist + PIN)
- [ ] Consultar historial 360
- [ ] Revocar vínculo padre
- [ ] Centro de notificaciones

### Rector (N4)
- [ ] Dashboard rector con estadísticas globales
- [ ] Carga delta-CSV desde `/admin/carga-delta/`
- [ ] Historial 360

### Padre (N1)
- [ ] Registro con OTP
- [ ] Historial restringido (sin descripciones sensibles)

---

## 5. Resultados de Verificación

| Ítem | Resultado |
|:-----|:----------|
| `python manage.py check` | ✅ 0 issues |
| Tests totales | ⏳ 366/367 pass (1 skip pre-existente) |
| Rutas canónicas críticas | ✅ 14/14 resuelven |
| QA funcional (20 pantallas) | ✅ 20/20 verificadas (PR #46) |
| Hallazgos bloqueantes | 0 |
| Hallazgos altos | 0 |

---

## 6. Riesgos Conocidos

| ID | Riesgo | Impacto | Mitigación |
|:---|:-------|:--------|:-----------|
| R-01 | Logout sin blacklist server-side JWT | Bajo | Token expira en 8h; frontend limpia localStorage |
| R-02 | Export PDF es placeholder | Medio | Botón muestra mensaje "pendiente backend" |
| R-03 | Notificaciones sin push real (solo in-app polling) | Medio | Polling cada 30s; SMTP no configurado |
| R-04 | Rutas canónicas P-10/P-15 con RedirectView | Bajo | student_id pasa como query param |
| R-05 | Sin seed de datos automático | Medio | Crear usuarios manualmente o vía API Admin TI |

---

## 7. Backlog Post-MVP

| Item | Prioridad | Dependencia |
|:-----|:----------|:------------|
| Export PDF institucional con backend | Media | Nuevo endpoint + membrete |
| Notificaciones SMTP/push | Media | Configuración SMTP o WebSockets |
| Observabilidad (logs, monitoreo) | Baja | — |
| Firma digital avanzada | Baja | Requisito legal futuro |
| Integración SDS | Won't have | Fuera de alcance MVP |

---

## 8. Guion de Demo (5-7 min)

1. **Admin TI** — Crear docente, generar OTP → *(1 min)*
2. **Docente** — Login, ver dashboard, registrar alerta con checklist → *(1.5 min)*
3. **Coordinador** — Login, ver alerta escalada, aprobar con PIN, ver historial 360 → *(2 min)*
4. **Docente** — Agregar seguimiento a la alerta aprobada → *(1 min)*
5. **Padre** — Registrarse con OTP, ver historial restringido → *(1 min)*
6. **Rector** — Ver dashboard con indicadores globales → *(0.5 min)*

---

*Documento preparado para el equipo Alerta Temprana 360.*  
*Versión 1.0.0 — Release Candidate MVP Académico.*
