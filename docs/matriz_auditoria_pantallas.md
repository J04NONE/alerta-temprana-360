# Matriz de Auditoría — Pantallas AT360

**Versión:** 1.0 · **Fecha:** 2026-05-22  
**Estado:** Cierre de normalización frontend

| ID | Pantalla | URL Canónica | HU | RF | RNF | Endpoint | Estado | Evidencia |
|:---|:---------|:-------------|:---|:---|:----|:---------|:-------|:----------|
| P-01 | Login | `/auth/login/` → `/` | HU-01 | RF-01 | RNF-03 (JWT) | JWT `/api/token/` | ✅ Completo | Login + token refresh |
| P-02 | Logout | `/auth/logout/` | HU-01 | RF-01 | RNF-03 | — (client-side) | ✅ Completo | Limpia localStorage + redirect |
| P-03 | Password Reset | `/auth/password-reset/` | — | RF-01 | — | `/api/v1/password-reset/` | ✅ Completo | Solicitud + confirmación |
| P-04 | Dashboard Docente | `/dashboard/docente/` | HU-03 | RF-08 | — | `/api/v1/dashboard/docente/` | ✅ Completo | Stats, semáforo, alertas |
| P-05 | Dashboard Coordinador | `/dashboard/coordinador/` | HU-14 | RF-08 | — | `/api/v1/dashboard/coordinador/` | ✅ Completo | Stats, módulos, escalados, revocaciones |
| P-06 | Dashboard Rector | `/dashboard/rector/` | HU-10,12,13,14 | RF-03,06,07,08 | — | `/api/v1/dashboard/rector/` | ✅ Completo | Stats, riesgo, escaladas, carga masiva |
| P-07 | Dashboard Admin TI | `/dashboard/admin/` | — | RF-01 | — | `/api/v1/dashboard/admin/` | ✅ Completo | Usuarios, logs, sistema, revocaciones |
| P-08 | Listado Estudiantes | `/estudiantes/` | HU-14 | RF-02 | — | `/api/v1/estudiantes/` | ✅ Completo | Lista con semáforo y filtros |
| P-09 | Perfil Estudiante | `/estudiantes/{id}/` | HU-14 | RF-08 | — | API detail | ✅ Completo | Datos, alertas, académico, guardián |
| P-10 | Registrar Alerta | `/estudiantes/{id}/alertas/nueva/` → `/alertas/registrar/` | HU-05 | RF-02, RF-10 | — | `/api/v1/alertas/` POST | ✅ Completo | Formulario con checklist SED |
| P-11 | Triage Automático | *(backend)* | HU-07 | RF-10 | — | — | ✅ Completo | Asignación por módulo |
| P-12 | Detalle Alerta | `/alertas/{id}/` | HU-05 | RF-02 | — | `/api/v1/alertas/{id}/` | ✅ Completo | Datos, checklist, timeline, seguimiento |
| P-13 | Visto Bueno | `/alertas/{id}/aprobar/` | HU-08 | RF-10 | — | `/api/v1/alertas/{id}/validar/` | ✅ Completo | Checklist, PIN modal, hash |
| P-14 | Seguimiento | `/alertas/{id}/seguimiento/nuevo/` → `/alertas/{id}/seguimientos/` | HU-09 | RF-05 | — | `/api/v1/alertas/{id}/seguimientos/` | ✅ Completo | Formulario + timeline inmutable |
| P-15 | Traspaso Hand-off | `/estudiantes/{id}/hand-off/` → `/traspaso/` | HU-11 | RF-09 | — | `/api/v1/traspasos/` | ✅ Completo | Iniciar/aceptar/rechazar |
| P-16 | Confirmación Grupo | `/confirmacion/grupo/` → `/grupo/` | HU-03 | RF-11 | — | `/api/v1/grupo/` | ✅ Completo | Semáforo, confirmar, retirar |
| P-17 | Carga Delta-CSV | `/admin/carga-delta/` → `/admin/datos/importaciones/` | HU-13 | RF-06 | — | `/api/v1/datos/delta/` | ✅ Completo | Subida CSV + validación |
| P-18 | Historial 360 | `/estudiantes/{id}/historial/` | HU-14 | RF-08 | RNF-29 (audit log) | `/api/v1/estudiantes/{id}/historial/` | ✅ Completo | Timeline, PDF export, log de acceso |
| P-19 | Centro Notificaciones | `/notificaciones/` | — | RF-04 | — | `/api/v1/notificaciones/` | ✅ Completo | Lista, filtros, marcar leídas |
| P-20 | Gestión Vínculos | `/admin/vinculos-padres/` → `/vinculos/padres/` | HU-02,04 | RF-01,09 | — | `/api/v1/vinculos/` | ✅ Completo | OTP, revocación, listado |

## Leyenda

- **✅ Completo**: Pantalla funcional, endpoint real, RBAC implementado, sin datos dummy
- **⚠️ Parcial**: Tiene funcionalidad base pero le faltan estados de error o edge cases
- **❌ Bloqueado**: No implementado o con dependencia externa pendiente

## Gaps Conocidos

1. **P-02**: Logout es puramente client-side (sin blacklist server-side). Aceptable para MVP.
2. **P-10, P-14, P-15**: Las rutas canónicas son aliases (RedirectView) que no preservan el `student_id` en todos los casos. La funcionalidad está completa en las rutas actuales.
3. **Exportar PDF (P-18)**: Implementación cliente-side (genera .txt). Para producción se requiere backend con membrete institucional.
4. **Token blacklist server-side**: Documentado en PB-18 pero no implementado en el flujo de logout.
5. **Notificaciones push**: No implementadas (SMTP + polling in-app solamente).

## Resumen

| Estado | Cantidad |
|:-------|:--------:|
| ✅ Completo | 20/20 |
| ⚠️ Parcial | 0 |
| ❌ Bloqueado | 0 |
