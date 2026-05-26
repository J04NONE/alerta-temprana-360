# Hallazgos de Pruebas Manuales - AT360

Fecha de inicio: 2026-05-25  
Plan base: `C:/Users/RLZ/Downloads/PLAN_PRUEBAS_MANUALES.md`

## Estado de ejecucion
- En curso.
- Se inicio con smoke tecnico para validar entorno antes de recorrer HU por HU.

## Hallazgos encontrados

### H-001 - Entorno bloquea ejecucion de Python para pruebas automatizadas
- Fecha/hora: 2026-05-25
- Severidad: Alta
- Paso relacionado: Preparacion (requisito previo de correr comandos Django)
- Comando:
  - `.venv\Scripts\python.exe manage.py check`
  - `.venv\Scripts\python.exe manage.py test tests.test_alertas tests.test_seguimientos -v 2`
- Resultado esperado:
  - Ejecutar `check` y tests sin error de acceso al ejecutable.
- Resultado actual:
  - Error del sistema: `The file cannot be accessed by the system.`
- Impacto:
  - No permite correr pruebas automatizadas desde este entorno de ejecucion.
- Evidencia:
  - Mensaje exacto capturado en consola (Codex shell).
- Sugerencia:
  - Validar permisos de ejecucion para `python.exe`/`.venv` en el equipo local o ejecutar estas pruebas directamente desde tu PowerShell local fuera del sandbox.

## Verificaciones smoke completadas
- `GET http://localhost:8000/` responde `200` (servidor web activo).

## Siguiente bloque de pruebas (manual UI)
- Fase 1: Login/Logout por rol (1.1 a 1.8).
- Fase 3C + 3D: Registrar alerta + detalle/seguimiento.
- Fase 4D + 5B: Historial 360 por Coordinador y Rector.
- Fase 4C: Revocacion de vinculos OTP (P-20).
