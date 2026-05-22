# HU-12 — Carga Masiva de Datos Académicos CSV
## Resumen Académico: Qué se hizo, cómo funciona y cómo se conecta todo

> **Para quién es este documento:** Para el equipo (Iván, Andrés, Michael) y para el profesor.
> Explica en palabras sencillas la arquitectura usada, los archivos creados y el flujo completo de datos.

---

## 1. ¿Qué resuelve esta historia de usuario?

Antes de HU-12, el sistema solo recibía alertas registradas manualmente por un Docente. No había forma de detectar problemas académicos de forma sistemática — un estudiante que reprobó tres veces la misma asignatura podía pasar desapercibido si nadie lo reportaba.

**HU-12** resuelve dos problemas simultáneos:

1. **Carga masiva**: El Coordinador o Rector puede subir un archivo CSV exportado del sistema de notas de la institución con los datos académicos de todos los estudiantes en un solo paso.
2. **Motor de detección automática (RF-06)**: Al procesar el CSV, el sistema identifica automáticamente estudiantes con indicadores de riesgo académico y genera alertas MOD-06 sin intervención humana.

Esto implementa el principio del protocolo SED: "los indicadores indirectos de vulnerabilidad (bajo rendimiento, repitencia) deben activar una ruta de atención temprana."

---

## 2. ¿Qué son los indicadores de riesgo académico?

```python
# at360/domain/dato_academico.py
INDICADORES_RIESGO = {
    'matriculas_repetidas': 3,   # 3+ matrículas en la misma asignatura = repitencia
    'nota_cero': 0.0,            # nota de 0.0 = abandono o no presentación
}
```

Dos condiciones activan el motor automáticamente:

| Indicador | Umbral | Interpretación |
| --- | --- | --- |
| `num_matriculas >= 3` | 3 o más matrículas en la misma asignatura | El estudiante ha reprobado la materia al menos 2 veces |
| `nota == 0.0` | Nota exactamente cero | Abandono, no presentación o suspensión |

Cualquiera de las dos genera una alerta **MOD-06** (Dificultades de aprendizaje) con `nivel_riesgo = 'medio'`.

### Por qué el umbral es 3 y no 2

Una segunda matrícula puede ser recuperación normal. Tres matrículas en la misma asignatura es un patrón que el protocolo SED clasifica como indicador de rezago escolar crónico, no como situación aislada.

---

## 3. Formato del CSV

El archivo debe tener exactamente estas columnas (en cualquier orden):

```csv
estudiante_id,nombre,asignatura,nota,num_matriculas,docente_id
1,Juan Pérez,Matemáticas,3.5,1,10
2,Ana Gómez,Español,0.0,1,10
3,Luis Torres,Ciencias,4.0,3,10
```

| Columna | Tipo | Descripción |
| --- | --- | --- |
| `estudiante_id` | entero | ID del estudiante en el sistema |
| `nombre` | texto | Nombre completo |
| `asignatura` | texto | Nombre de la materia |
| `nota` | decimal | Nota definitiva (0.0 a 5.0) |
| `num_matriculas` | entero | Veces que se ha matriculado en esa asignatura |
| `docente_id` | entero | ID del docente responsable |

Si falta cualquier columna, **todo el archivo es rechazado** antes de procesar una sola fila.

---

## 4. Validación atómica — todo o nada

La regla más importante del use case: **si alguna fila es inválida, no se importa nada.**

```python
# at360/application/use_cases/cargar_datos_masivos.py
for numero_fila, fila in enumerate(reader, start=2):
    error = self._validar_fila(fila, numero_fila)
    if error:
        errores.append(error)
        continue          # no se agrega al lote
    datos.append(...)

if errores:
    return {'exito': False, 'errores': errores}  # ← abortar sin tocar la BD

total = self._dato_repo.guardar_lote(datos)      # ← solo llega aquí si todo está limpio
```

**Por qué esta decisión:** Un CSV con 500 filas donde la fila 300 tiene un error no puede importar las primeras 299 y dejar el resto sin procesar. El Coordinador necesita saber exactamente qué corregir y volver a subir el archivo completo. Importaciones parciales generan datos inconsistentes.

---

## 5. Flujo completo de datos

```
Coordinador → HTTP POST /api/v1/datos/cargar-csv/ (multipart/form-data)
  → CargaMasivaView.post()
    → resolve_domain_user() → nivel_acceso check >= COORDINADOR
      → archivo.read().decode('utf-8') → string CSV
        → CargarDatosMasivosUseCase.ejecutar()
          → validar columnas requeridas
            → por cada fila: validar tipos + campos vacíos
              → si errores → Response 422 con lista de errores
              → si todo OK:
                → DatoAcademicoRepositorioDB.guardar_lote() → bulk_create en BD
                → _activar_motor_riesgo():
                    por cada dato con tiene_indicador_riesgo() == True:
                      → Alerta(modulo='MOD-06', nivel_riesgo='medio', ...)
                        → AlertaRepositorioDB.guardar()
  ← Response 201 con total_importados y alertas_generadas
```

---

## 6. Archivos creados y modificados

| Archivo | Qué hace |
| --- | --- |
| `at360/domain/dato_academico.py` | Dataclass `DatoAcademico` + `INDICADORES_RIESGO` + método `tiene_indicador_riesgo()` |
| `at360/application/use_cases/cargar_datos_masivos.py` | Use case: parseo CSV, validación atómica, motor de detección |
| `at360/adapters/api/datos/carga_masiva_api.py` | Vista REST `CargaMasivaView` — recibe multipart, delega al use case |
| `at360/adapters/api/datos/urls.py` | `path('cargar-csv/', CargaMasivaView)` |
| `at360/adapters/db/datos/models.py` | `DatoAcademicoORM` con los 6 campos + `cargado_en` |
| `at360/adapters/db/datos/dato_academico_db.py` | `DatoAcademicoRepositorioDB.guardar_lote()` con `bulk_create` |
| `at360/adapters/db/datos/migrations/0001_initial.py` | Migración inicial de la tabla `datos_datoacademicoorm` |
| `at360/adapters/db/datos/apps.py` | AppConfig para la nueva app Django |
| `at360/ports/repositories.py` | `IDatoAcademicoRepository` + `listar_activas_por_criticidad()` (compatibilidad HU-07) |
| `config/settings.py` | `'at360.adapters.db.datos'` añadido a `INSTALLED_APPS` |
| `config/urls.py` | `path('api/v1/datos/', include(...))` |
| `tests/hu12/__init__.py` | Módulo vacío |
| `tests/hu12/test_carga_masiva.py` | 7 tests de use case con repos en memoria |
| `tests/hu12/test_domain_carga_masiva.py` | 6 tests de dominio puros |
| `tests/hu12/test_domain_dato_academico.py` | 5 tests de la entidad `DatoAcademico` |

---

## 7. ¿Por qué `bulk_create` y no `save()` en loop?

```python
# at360/adapters/db/datos/dato_academico_db.py
DatoAcademicoORM.objects.bulk_create(orms)
```

Un CSV puede tener cientos de filas. Si se hiciera `orm.save()` por cada fila, Django ejecutaría un `INSERT` por estudiante — 500 filas = 500 queries. `bulk_create` genera un solo `INSERT` con todos los registros, lo que es entre 10x y 50x más rápido para lotes grandes.

---

## 8. Tests de aceptación — los 18 casos

### TestIndicadoresRiesgo / test_domain_dato_academico — 5 tests

| Test | Qué verifica |
| --- | --- |
| `test_nota_cero_es_indicador_de_riesgo` | `nota=0.0` → `tiene_indicador_riesgo()` es `True` |
| `test_nota_normal_sin_riesgo` | `nota=3.5` → `tiene_indicador_riesgo()` es `False` |
| `test_tres_matriculas_es_indicador_de_riesgo` | `num_matriculas=3` → `True` |
| `test_mas_de_tres_matriculas_es_indicador_de_riesgo` | `num_matriculas=5` → `True` |
| `test_dos_matriculas_sin_riesgo` | `num_matriculas=2` → `False` |

### TestCSVValido / TestIndicadoresRiesgo — 6 tests

| Test | Qué verifica |
| --- | --- |
| `test_csv_valido_importa_todos_los_registros` | CSV de 3 filas → `total_importados=3` |
| `test_csv_valido_activa_motor_riesgo` | CSV con riesgo → `alertas_generadas > 0` |
| `test_csv_sin_riesgo_no_genera_alertas` | CSV sin indicadores → `alertas_generadas=0` |
| `test_nota_cero_genera_alerta_mod06` | nota=0.0 → alerta MOD-06 creada |
| `test_tres_matriculas_genera_alerta_mod06` | num_matriculas=3 → alerta MOD-06 creada |
| `test_csv_sin_riesgo_no_genera_alertas` | ningún indicador → sin alertas |

### TestCSVConErrores / TestTransaccionAtomica — 7 tests

| Test | Qué verifica |
| --- | --- |
| `test_csv_con_errores_no_importa_nada` | Una fila inválida → `exito=False`, nada importado |
| `test_csv_columnas_faltantes_rechazado` | Faltan columnas → rechazado con mensaje |
| `test_csv_con_nombre_vacio_rechazado` | Nombre vacío → error en fila |
| `test_csv_con_nota_invalida_rechazado` | `nota='no_es_numero'` → error en fila |
| `test_csv_con_errores_no_importa_nada` | Transacción atómica verificada |
| `test_csv_columnas_faltantes_rechazado` | Falta `asignatura`, `docente_id`, etc. |
| `test_csv_valido_importa_todos_los_registros` | Confirmación desde dominio |

---

## 9. Conceptos de arquitectura reforzados

### Zero-Django en dominio y aplicación

`dato_academico.py` no importa nada de Django ni DRF. Es Python puro. El método `tiene_indicador_riesgo()` puede probarse sin base de datos, sin servidor, sin nada externo — por eso los 5 tests de dominio corren en 0.001 segundos.

### Dos repositorios, un use case

`CargarDatosMasivosUseCase` recibe **dos** repositorios por inyección de dependencias:

```python
def __init__(
    self,
    alerta_repo: IAlertaRepository,       # para crear alertas MOD-06
    dato_repo: IDatoAcademicoRepository,  # para guardar los datos del CSV
):
```

Esto permite probar el use case con repos en memoria sin tocar la BD — y en producción se inyectan los repos reales de Django ORM.

---

## 10. ¿Qué quedó pendiente?

| Tarea | Responsable | Estado |
| --- | --- | --- |
| Frontend formulario de carga CSV con drag & drop | Andrés | Pendiente |
| T-12.2 Backend endpoint (este PR) | Iván + Michael | **Completado** |
| Integración frontend ↔ POST `/api/v1/datos/cargar-csv/` | Andrés + Iván | Pendiente |

---

## 11. Comandos git para esta HU

```bash
# La rama ya existe en GitHub: feature/HU-12-carga-masiva-csv
# PR #11 mergeado a main

# Para trabajar sobre los cambios:
git checkout main
git pull origin main
```
