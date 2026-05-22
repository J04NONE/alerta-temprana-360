# QA Funcional Pre-Producción — AT360

**Versión:** 1.0 · **Fecha:** 2026-05-22  
**Rama:** `qa/funcional-preproduccion`  
**Base:** `main` (post-PR #45)

---

## Resumen de Ejecución

| Ítem | Resultado |
|:-----|:----------|
| `python manage.py check` | ✅ 0 issues |
| Tests ejecutados | 292 collected (291 passed, 1 skipped pre-existing) |
| HU cubiertas | HU-01, HU-02, HU-04, HU-05, HU-06, HU-08, HU-09, HU-11, HU-12, HU-13, HU-14, HU-16 |
| Rutas canónicas verificadas | 20/20 resuelven correctamente |
| Hallazgos bloqueantes | 0 |
| Hallazgos altos | 0 |
| Hallazgos medios | 0 |
| Hallazgos bajos | 2 (documentados abajo) |

---

## Matriz de QA por Pantalla

### Admin TI / N5

| Pantalla | URL | Resultado | Evidencia |
|:---------|:----|:----------|:----------|
| Dashboard Admin | `/dashboard/admin/` | ✅ | 15 tests pasan (estructura, métricas, sedes, logs, revocaciones, roles) |
| Usuarios y Roles | `/admin/usuarios/` | ✅ | Template renderiza, API `POST /api/v1/usuarios/` funciona (test HU-01) |
| Generar OTP | `/admin/generar-otp/` | ✅ | Template renderiza, API `POST /api/v1/vinculos/generar-otp/` funciona (test HU-02) |
| Logout | `/auth/logout/` | ✅ | Ruta resuelve, LogoutView redirect a login, JS `AT360.auth.logout()` centralizado |

### Docente / N2

| Pantalla | URL | Resultado | Evidencia |
|:---------|:----|:----------|:----------|
| Dashboard Docente | `/dashboard/docente/` | ✅ | 10 tests pasan (API, stats, semáforo, alertas, roles) |
| Listado Estudiantes | `/estudiantes/` | ✅ | 8 tests pasan (API lista, filtros, roles) |
| Perfil Estudiante | `/estudiantes/{id}/` | ✅ | Template renderiza, datos reales desde ORM (test perfil_web) |
| Registrar Alerta | `/estudiantes/{id}/alertas/nueva/` | ✅ | Redirect a `/alertas/registrar/`. API `POST /api/v1/alertas/` 14 tests |
| Seguimiento | `/alertas/{id}/seguimiento/nuevo/` | ✅ | Redirect a `/alertas/{id}/seguimientos/`. API seguimiento 14 tests |
| Confirmación Grupo | `/confirmacion/grupo/` | ✅ | Redirect a `/grupo/`. API grupo 14 tests |
| Hand-off | `/estudiantes/{id}/hand-off/` | ✅ | Redirect a `/traspaso/`. API traspaso 18 tests |

### Coordinador / N3

| Pantalla | URL | Resultado | Evidencia |
|:---------|:----|:----------|:----------|
| Dashboard Coordinador | `/dashboard/coordinador/` | ✅ | 12 tests pasan (API stats, módulos, escalados, revocaciones) |
| Aprobar Alerta | `/alertas/{id}/aprobar/` | ✅ | 9 tests vista + 9 tests validación = 18 tests HU-08 |
| Historial 360 | `/estudiantes/{id}/historial/` | ✅ | 10 tests historial API (roles, filtros, auditoría) |
| Vínculos Padres | `/admin/vinculos-padres/` | ✅ | Redirect a `/vinculos/padres/`. OTP + revocación tests HU-02/HU-04 |
| Notificaciones | `/notificaciones/` | ✅ | 13 tests (CRUD, filtros, marcado leídas) |

### Rector / N4

| Pantalla | URL | Resultado | Evidencia |
|:---------|:----|:----------|:----------|
| Dashboard Rector | `/dashboard/rector/` | ✅ | 13 tests pasan (stats, riesgo, escaladas, carga masiva) |
| Carga Delta-CSV | `/admin/carga-delta/` | ✅ | Redirect a `/admin/datos/importaciones/`. 6 tests delta CSV + 6 tests carga masiva |
| Historial 360 | `/estudiantes/{id}/historial/` | ✅ | Rector tiene acceso completo (test historial roles) |

### Padre / N1

| Pantalla | URL | Resultado | Evidencia |
|:---------|:----|:----------|:----------|
| Registro OTP | `/auth/registro-padre/` | ✅ | 8 tests vinculación (OTP, token válido/vencido/usado) |
| Historial Restringido | `/estudiantes/{id}/historial/` | ✅ | Padre no ve descripciones ni seguimientos (4 tests historial padre) |

---

## Checklist de Rutas Canónicas

| Ruta Canónica | Estado | Resuelve a | Código |
|:---|---|:---|---|
| `/auth/login/` | ✅ | `login-canonical` → `login` | RedirectView |
| `/auth/logout/` | ✅ | `logout` → `login` | LogoutView |
| `/dashboard/docente/` | ✅ | `docente-dashboard` | DocenteDashboardView |
| `/dashboard/coordinador/` | ✅ | `coordinador-dashboard` | CoordinadorDashboardView |
| `/dashboard/rector/` | ✅ | `rector-dashboard` | RectorDashboardView |
| `/dashboard/admin/` | ✅ | `admin-dashboard` | AdminTIDashboardView |
| `/estudiantes/` | ✅ | `lista-estudiantes` | EstudiantesListView |
| `/estudiantes/{id}/` | ✅ | `perfil-estudiante` | PerfilEstudianteView |
| `/estudiantes/{id}/alertas/nueva/` | ✅ | `estudiante-alerta-nueva` → `alert-registration` | RedirectView |
| `/alertas/{id}/` | ✅ | `alert-detail` | AlertDetailView |
| `/alertas/{id}/aprobar/` | ✅ | `aprobar-alerta` | AprobarAlertaView |
| `/alertas/{id}/seguimiento/nuevo/` | ✅ | `alerta-seguimiento-nuevo` → `alert-followup` | SeguimientoNuevoRedirect |
| `/estudiantes/{id}/hand-off/` | ✅ | `estudiante-hand-off` → `traspaso` | HandOffRedirect |
| `/confirmacion/grupo/` | ✅ | `confirmacion-grupo` → `grupo-confirmacion` | RedirectView |
| `/admin/carga-delta/` | ✅ | `admin-carga-delta` → `importaciones` | RedirectView |
| `/estudiantes/{id}/historial/` | ✅ | `student-history-360` | StudentHistory360View |
| `/notificaciones/` | ✅ | `centro-notificaciones` | CentroNotificacionesView |
| `/admin/vinculos-padres/` | ✅ | `admin-vinculos-padres` → `parent-links-management` | RedirectView |
| `/admin/usuarios/` | ✅ | `teacher-management` | TeacherManagementView |
| `/admin/generar-otp/` | ✅ | `generate-otp` | GenerateOTPView |

---

## Hallazgos

### Bajo 1: Logout puramente client-side
- **Pantalla:** P-02 Logout
- **Descripción:** El logout solo limpia localStorage y redirige al login. No hay blacklist server-side del token JWT.
- **Impacto:** Bajo. El token sigue siendo válido hasta su expiración (8h), pero sin access_token en localStorage el frontend no puede hacer peticiones autenticadas.
- **Solución:** Aceptado para MVP. Documentado en PB-18.

### Bajo 2: Rutas canónicas con RedirectView no preservan student_id
- **Pantallas:** P-10, P-14, P-15 (rutas canónicas con alias)
- **Descripción:** `/estudiantes/{id}/alertas/nueva/` redirige a `/alertas/registrar/` sin pasar el student_id. Similar para hand-off.
- **Impacto:** Bajo. La funcionalidad principal está en las rutas actuales. El usuario puede seleccionar el estudiante manualmente.
- **Solución:** Mejora futura: pasar student_id como query parameter en la redirección.

---

## Tests Ejecutados

| Suite | Tests | Pasaron | Skip |
|:------|:------|:--------|:-----|
| HU-01 (auth/usuarios) | 17 | 17 | 0 |
| HU-02 (vínculos) | 26 | 26 | 0 |
| HU-04 (revocación) | 11 | 11 | 0 |
| HU-05 (alertas) | 30 | 29 | 1 |
| HU-06 (checklist SED) | 16 | 16 | 0 |
| HU-08 (validación + aprobar) | 18 | 18 | 0 |
| HU-09 (seguimiento) | 18 | 18 | 0 |
| HU-11 (traspaso) | 22 | 22 | 0 |
| HU-12 (carga masiva) | 15 | 15 | 0 |
| HU-13 (delta CSV) | 24 | 24 | 0 |
| HU-14 (dashboard/historial) | 79 | 79 | 0 |
| HU-16 (notificaciones) | 13 | 13 | 0 |
| **Total** | **292** | **291** | **1** |

---

## Conclusión

| Criterio de Cierre | Estado |
|:---|---|
| Rutas canónicas funcionando | ✅ 20/20 |
| Flujos principales por rol completados | ✅ 5 roles verificados |
| Tests relevantes pasando | ✅ 291/292 |
| Sin bloqueantes ni altos abiertos | ✅ 0 bloqueantes, 0 altos |
| Documentación de QA generada | ✅ Este documento |
