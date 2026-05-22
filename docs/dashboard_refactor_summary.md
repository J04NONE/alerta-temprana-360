# Dashboard Refactor y Mejoras UX

## Resumen de cambios aplicados en main (PRs #45, #46, #47)

### P-07 Admin Dashboard (PR #45)
- Nuevo dashboard para Admin TI con estadísticas del sistema
- API endpoint `api/v1/dashboard/admin/` con datos de usuarios, alertas, importaciones
- Template `admin_dashboard.html` con cards, tablas y gráficos
- JS `admin_dashboard.js` con lógica de carga y filtros

### Normalización de rutas (PR #45)
- Rutas canónicas en web/urls.py: `/dashboard/admin/`, `/dashboard/docente/`, etc.
- Redirección por rol desde `/dashboard/` al dashboard correspondiente
- Sidebar dinámico según `data-nivel-min` (protege vistas por rol)

### Hardening producción MVP (PR #47)
- Logout server-side con destrucción de sesión y redirect a login
- Export placeholder para reportes
- Mejoras en `alert_registration.html`: validaciones, feedback visual
- Sidebar: iconos actualizados, enlaces corregidos
- `at360-core.js`: funciones de utilidad (timeAgo, escapeHtml, request)
- `historial360-real.js`: limpieza de código legacy

### QA funcional (PR #46)
- Matriz de auditoría de pantallas: 20/20 pantallas verificadas
- 291 tests, 0 bloqueantes

### Release MVP Académico (PR #48)
- Documento de entrega con scope, arquitectura, y smoke test
