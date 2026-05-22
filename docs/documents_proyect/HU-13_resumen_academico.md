# HU-13 — Carga Incremental de Novedades de Matrícula (Delta-CSV)
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.

---

## 1. ¿Qué resuelve esta historia de usuario?

La carga masiva de HU-12 reemplaza toda la base de datos académica en cada carga. Cuando hay un traslado de 5 estudiantes a mitad de semestre, no tiene sentido recargar 800 registros para cambiar 5.

**HU-13** implementa el **Delta-CSV**: un archivo que declara *solo los cambios*. El sistema aplica únicamente lo que está en el delta y no toca ningún registro no mencionado.

Tres tipos de novedad:
| `tipo_novedad` | Qué hace |
|---|---|
| `traslado` | Mueve el estudiante del docente origen al nuevo. Semáforo → **amarillo** |
| `retiro` | Desactiva el vínculo. Si hay alertas activas: bloquea y notifica al Coordinador |
| `nueva_asignacion` | Crea vínculo con el docente. Semáforo → **amarillo** |

---

## 2. El semáforo amarillo (nuevo en HU-13)

HU-03 introdujo verde/rojo. HU-13 añade **amarillo**: "novedad detectada — el docente no eligió activamente a este estudiante, le llegó por delta".

```python
# at360/domain/grupo.py — campo añadido
novedad_pendiente: bool = False

def semaforo(self) -> str:
    if self.novedad_pendiente:
        return 'amarillo'
    return 'rojo' if self.confirmacion_vencida() else 'verde'
```

El docente borra el amarillo confirmando su grupo (`POST /api/v1/grupo/confirmar/`), que ahora también hace `novedad_pendiente=False` en la BD.

| Semáforo | Condición |
|---|---|
| `amarillo` | `novedad_pendiente=True` (llegó por Delta-CSV) |
| `rojo` | Sin confirmar o confirmación vencida |
| `verde` | Confirmado y vigente |

---

## 3. Formato del Delta-CSV

```csv
tipo_novedad,estudiante_id,nombre,docente_nuevo_id,docente_origen_id
traslado,101,Juan Perez,5,3
retiro,102,Maria Garcia,,3
nueva_asignacion,103,Carlos Lopez,7,
```

Columnas obligatorias: `tipo_novedad`, `estudiante_id`, `nombre`, `docente_nuevo_id`, `docente_origen_id`.

Reglas de campos por tipo:
- **traslado**: requiere `docente_nuevo_id` y `docente_origen_id`
- **retiro**: requiere `docente_origen_id`; `docente_nuevo_id` vacío
- **nueva_asignacion**: requiere `docente_nuevo_id`; `docente_origen_id` vacío

---

## 4. Validación atómica (igual que HU-12)

Si **cualquier fila** del CSV falla la validación estructural (tipo inválido, campo vacío, ID no numérico), el sistema rechaza **todo el archivo** antes de tocar la base de datos. Ningún cambio parcial.

Los errores de ejecución (p. ej. estudiante no encontrado en el grupo de origen) se reportan como `bloqueados` en el resultado y no detienen el procesamiento del resto.

---

## 5. Retiro bloqueado por alerta activa

Si un estudiante marcado como `retiro` tiene alertas en estado `activa` o `en_seguimiento`:
1. El retiro se **salta** (no se desactiva el GrupoAsignacion)
2. Se registra evento `RETIRO_BLOQUEADO` en auditoría
3. El estudiante aparece en `bloqueados` con el mensaje: *"Tiene N alerta(s) activa(s). Requiere Hand-off antes de retirar."*

El docente debe usar el flujo de HU-11 (TraspasoResponsabilidad) para resolver el caso antes de que el retiro pueda completarse.

---

## 6. Conexión con HU-03, HU-11 y HU-12

| HU | Conexión |
|---|---|
| HU-03 | `confirmar_grupo` ahora resetea `novedad_pendiente=False` |
| HU-11 | `AceptarTraspasoUseCase` usa `crear_asignacion(..., novedad_pendiente=False)` — traspaso manual no es novedad, el receptor eligió aceptar |
| HU-12 | Delta comparte el endpoint padre `/api/v1/datos/` pero con ruta `/delta/` separada |

---

## 7. Flujo completo

### Carga delta (POST /api/v1/datos/delta/)

```
Admin → HTTP POST multipart/form-data {archivo: delta.csv}
  → DeltaCSVView
    → resolve_domain_user() → nivel_acceso en (RECTOR, COORDINADOR)
      → CargarDeltaCSVUseCase.ejecutar()
        → Fase 1: validar todas las filas (sin BD)
          → si errores → Response 422 {errores}
        → Fase 2: procesar fila por fila
          → traslado: remover_estudiante + crear_asignacion(novedad=True)
          → retiro: listar alertas → si activas: log RETIRO_BLOQUEADO + skip
                                  → si no: remover_estudiante
          → nueva_asignacion: crear_asignacion(novedad=True)
  ← Response 200 {procesados, traslados, retiros, nuevas_asignaciones, bloqueados}
```

---

## 8. Archivos creados y modificados

| Archivo | Qué hace |
|---|---|
| `at360/domain/grupo.py` | Nuevo campo `novedad_pendiente: bool = False`; `semaforo()` devuelve 'amarillo' |
| `at360/ports/repositories.py` | `crear_asignacion` acepta `novedad_pendiente=False` |
| `at360/adapters/db/grupos/models.py` | Campo `novedad_pendiente = BooleanField(default=False)` |
| `at360/adapters/db/grupos/migrations/0002_novedad_pendiente.py` | Migración que agrega el campo |
| `at360/adapters/db/grupos/grupo_db.py` | `crear_asignacion` y `confirmar_grupo` actualizados; `_to_domain` incluye el campo |
| `at360/application/use_cases/cargar_delta_csv.py` | Use case principal: validación + procesamiento |
| `at360/adapters/api/datos/delta_csv_api.py` | `DeltaCSVView` — POST `/api/v1/datos/delta/` |
| `at360/adapters/api/datos/urls.py` | Ruta `delta/` añadida |
| `tests/hu13/test_delta_csv.py` | 21 tests de aceptación |

---

## 9. Tests — los 21 casos

### TestSemaforoAmarillo — 3 tests (dominio puro)
| Test | Qué verifica |
|---|---|
| `test_novedad_pendiente_semaforo_es_amarillo` | `novedad_pendiente=True` → 'amarillo' |
| `test_sin_novedad_semaforo_es_rojo_si_vencido` | `novedad_pendiente=False` → lógica normal |
| `test_semaforo_existente_verde_no_afectado` | confirmación vigente → 'verde' intacto |

### TestValidacionDeltaCSV — 6 tests
| Test | Qué verifica |
|---|---|
| `test_csv_columnas_faltantes_rechazado` | Cabecera incompleta → exito=False |
| `test_tipo_novedad_invalido_rechazado` | tipo desconocido → error |
| `test_estudiante_id_no_entero_rechazado` | ID no numérico → error |
| `test_nombre_vacio_rechazado` | nombre vacío → error |
| `test_traslado_sin_docente_nuevo_rechazado` | falta campo requerido → error |
| `test_retiro_sin_docente_origen_rechazado` | falta campo requerido → error |

### TestDeltaTraslado — 4 tests
| Test | Qué verifica |
|---|---|
| `test_traslado_exitoso` | exito=True, traslados=1 |
| `test_traslado_elimina_del_origen` | docente origen pierde al estudiante |
| `test_traslado_crea_en_receptor_con_novedad` | receptor tiene `novedad_pendiente=True` |
| `test_traslado_semaforo_receptor_es_amarillo` | semaforo() == 'amarillo' |

### TestDeltaRetiro — 4 tests
| Test | Qué verifica |
|---|---|
| `test_retiro_sin_alertas_desactiva_grupo` | grupo desactivado |
| `test_retiro_con_alerta_activa_queda_bloqueado` | retiro=0, bloqueados=1 |
| `test_retiro_bloqueado_registra_auditoria` | evento RETIRO_BLOQUEADO |
| `test_retiro_bloqueado_no_modifica_grupo` | estudiante sigue activo |

### TestDeltaNuevaAsignacion — 1 test
| Test | Qué verifica |
|---|---|
| `test_nueva_asignacion_crea_grupo_con_novedad_amarillo` | novedad=True, semaforo='amarillo' |

### TestDeltaMixto — 3 tests
| Test | Qué verifica |
|---|---|
| `test_csv_con_multiples_tipos_procesados` | CSV con 3 tipos → procesados=3 |
| `test_csv_con_fila_invalida_rechaza_todo_sin_tocar_bd` | fila inválida → ningún cambio en BD |
| `test_delta_no_toca_estudiantes_no_mencionados` | estudiantes fuera del CSV no se modifican |

---
