# Manual de Usuario — Alerta Temprana 360

**Sistema de Soporte a Decisiones para la Convivencia Escolar**  
**Versión:** 1.0  
**Fecha:** 2026-05-21  
**Audiencia:** Docentes, Coordinadores de Convivencia, Rectores y Administradores

---

## 1. Introducción

### 1.1 ¿Qué es Alerta Temprana 360?

**AT360** es un sistema diseñado para que las instituciones educativas de Bogotá puedan **gestionar, dar seguimiento y escalar** situaciones que vulneran los derechos de los niños, niñas y adolescentes (NNA), en cumplimiento de la **Ley 1620 de 2013** (Ley de Convivencia Escolar) y los lineamientos de la **Secretaría de Educación del Distrito (SED)**.

### 1.2 ¿Por qué es necesario?

Actualmente, los reportes de convivencia, accidentalidad y riesgos socioemocionales se manejan en papel, Excel o sistemas aislados. Esto provoca:

- **Información fragmentada**: No hay una vista completa del estudiante
- **Intervención reactiva**: Se actúa cuando el incidente ya escaló
- **Falta de trazabilidad**: No hay historial unificado de seguimientos
- **Riesgos de privacidad**: Los datos sensibles no están protegidos adecuadamente

AT360 resuelve estos problemas al centralizar la información en una plataforma segura, accesible desde cualquier dispositivo móvil o computador.

### 1.3 Marco Legal

| Ley | Propósito |
|-----|-----------|
| **Ley 1620 de 2013** | Crea el Sistema Nacional de Convivencia Escolar y formación para el ejercicio de los Derechos Humanos, Sexuales y Reproductivos |
| **Ley 1581 de 2012** | Protección de datos personales — regula el manejo de información sensible de menores de edad |
| **Decreto 1965 de 2013** | Reglamenta la Ley 1620 — define la Ruta de Atención Integral (RAI) |

---

## 2. Módulos de Alerta SED

AT360 gestiona **seis módulos de alerta** definidos por la SED:

| Módulo | Código | Descripción |
|--------|:------:|-------------|
| Abuso y Violencia | **MOD-01** | Presuntos casos de maltrato físico, psicológico, negligencia o violencia sexual |
| Accidentalidad Escolar | **MOD-02** | Accidentes físicos dentro de la institución o en actividades escolares |
| Conducta Suicida | **MOD-03** | Ideación, intentos o autolesiones — requiere atención prioritaria |
| Consumo de SPA | **MOD-04** | Riesgos de adicción a sustancias psicoactivas |
| Maternidad y Paternidad Tempranas | **MOD-05** | Acompañamiento a estudiantes gestantes para garantizar permanencia |
| Trastornos de Aprendizaje | **MOD-06** | Alertas pedagógicas para apoyos personalizados — también se activa **automáticamente** cuando el sistema detecta notas de 0.0 o 3+ matrículas en una asignatura |

---

## 3. Roles de Usuario y Accesos

| Rol | Nivel | ¿Qué puede hacer? |
|-----|:-----:|-------------------|
| **Docente** | N2 | Registrar alertas y seguimientos de sus estudiantes |
| **Coordinador de Convivencia** | N3 | Supervisar alertas de la sede, aprobar reportes, escalar casos |
| **Rector / Admin Institución** | N4 | Reportes estadísticos, auditoría, supervisión general |
| **Administrador del Sistema** | N5 | Gestión técnica, roles, logs de auditoría |
| **Padre de Familia** | N1 | Consultar alertas de su hijo (vínculo verificado) |

> **Importante:** Un Docente solo puede ver las alertas de los estudiantes que tiene a cargo en su grupo. Un Coordinador ve todas las alertas de su sede.

---

## 4. Flujo de Trabajo de una Alerta

### 4.1 Paso 1: Registro de Alerta (Docente)

1. El Docente identifica una situación que requiere atención
2. Ingresa al sistema y selecciona **"Registrar Alerta"** en el dashboard
3. Completa el formulario obligatorio:
   - **Estudiante** (de su grupo asignado)
   - **Módulo SED** (MOD-01 a MOD-06)
   - **Descripción** del incidente
   - **Criticidad** (Alta, Media, Baja) — o se asigna automáticamente según el módulo
4. El sistema valida la información y la registra

### 4.2 Paso 2: Checklist SED (Obligatorio)

Como parte del registro, el Docente debe completar un **Checklist de Calidad**:

- **Modo:** ¿Cómo ocurrió el incidente? (presencial, virtual, durante descanso, en clase)
- **Tiempo:** ¿Cuándo ocurrió? (fecha y hora)
- **Lugar:** ¿Dónde ocurrió? (aula, patio, fuera de la institución)
- **Acciones inmediatas:** ¿Qué se hizo en el momento?

Este checklist garantiza que la información sea completa y útil para el Coordinador y, si es necesario, para las autoridades externas (ICBF, Comisaría de Familia).

### 4.3 Paso 3: Visto Bueno del Coordinador

1. El Coordinador recibe la alerta en su dashboard
2. Revisa la información y el checklist
3. Decide:
   - ✅ **Aprobar** — la alerta sigue su curso, se genera el reporte oficial
   - 🔄 **Solicitar correcciones** — el Docente recibe la alerta de vuelta para ajustar
   - ❌ **Rechazar** — la alerta se archiva con justificación

> **Importante:** Las alertas de criticidad **Alta** (MOD-01 Abuso, MOD-03 Conducta Suicida) no pueden ser despachadas a entes externos sin el Visto Bueno explícito del Coordinador.

### 4.4 Paso 4: Seguimiento (Bitácora)

1. El Docente o Coordinador puede registrar **seguimientos** en la alerta
2. Cada seguimiento incluye:
   - Descripción de la acción tomada
   - Fecha y hora automática (timestamp del servidor)
   - Tipo de intervención (pedagógica, psicosocial, remisión)
3. El historial de seguimientos es **inmutable** — no se puede modificar ni eliminar

### 4.5 Paso 5: Escalamiento Automático

Si una alerta **no recibe seguimiento** dentro de los plazos definidos, el sistema la escala automáticamente:

| Criticidad | Sin seguimiento después de | Escala a |
|:----------:|:--------------------------:|:--------:|
| **Alta** | 24 horas | Coordinador |
| **Media** | 48 horas | Coordinador |
| **Baja** | 72 horas | Coordinador |

> El sistema verifica cada 30 minutos las alertas que requieren escalamiento. Si el Coordinador tampoco actúa después del escalamiento, se genera una alerta de **"Riesgo de Ruptura de Ruta"** visible para el Rector.

### 4.6 Paso 6: Traspaso de Responsabilidad (Hand-off)

Si un Docente es trasladado y ya no puede atender a un estudiante con alertas activas:

1. El Docente **inicia un traspaso** designando al nuevo responsable (otro Docente o el Coordinador)
2. El receptor puede:
   - ✅ **Aceptar** — el estudiante se transfiere automáticamente al nuevo responsable
   - ❌ **Rechazar** — el Docente original sigue siendo responsable
3. Si nadie acepta en **48 horas**, el sistema alerta al Rector

> **Regla importante:** Un estudiante **no puede ser removido** del grupo de un Docente si tiene alertas activas o en seguimiento. Primero debe completarse el traspaso de responsabilidad.

---

## 5. Dashboard del Docente

### 5.1 Semáforo de Grupo

El dashboard del Docente muestra sus estudiantes con un semáforo visual:

| Color | Significado |
|:-----:|-------------|
| 🟢 **Verde** | Grupo confirmado — todo en orden |
| 🔴 **Rojo** | Confirmación vencida (más de 15 días sin confirmar) — acceso a detalles de alertas bloqueado |
| 🟡 **Amarillo** | (*Futura versión*) Novedades administrativas pendientes por carga Delta-CSV |

### 5.2 Confirmación Activa de Grupo

Cada **15 días**, el Docente debe confirmar que su grupo de estudiantes sigue vigente:

1. En el dashboard, el botón **"Confirmar Grupo"** aparece cuando faltan menos de 5 días para el vencimiento
2. Al hacer clic, el sistema renueva el período por 15 días más
3. Si el período vence, el dashboard se pone en **rojo** y el Docente no puede ver los detalles de las alertas hasta que confirme

### 5.3 Listado de Alertas

El Docente puede ver en su dashboard:
- Alertas activas de sus estudiantes (ordenadas por criticidad)
- Alertas que requieren seguimiento
- Historial completo de cada estudiante

---

## 6. Historial 360 del Estudiante

El **Historial 360** consolida toda la información de un estudiante en una sola vista:

- Todas las alertas registradas (activas y cerradas)
- Seguimientos realizados por cada alerta
- Escalamientos ocurridos
- Traspasos de responsabilidad

> **Acceso:** Docentes ven el historial de sus estudiantes. Coordinadores ven el historial de toda la sede. Padres ven solo el historial de su hijo vinculado.

---

## 7. Seguridad y Privacidad

### 7.1 Protección de Datos (Ley 1581)

AT360 implementa tres capas de seguridad para proteger la información sensible de los estudiantes:

1. **Aislamiento por Rol:** Cada usuario solo ve la información que le corresponde según su rol y grupo
2. **Confirmación Activa:** El acceso del Docente se bloquea automáticamente si no confirma su grupo cada 15 días
3. **Vinculación Segura de Padres:** Los padres se vinculan mediante un código único entregado físicamente por la institución — no se almacenan documentos de identidad sensibles

### 7.2 Recomendaciones para el Usuario

- **No compartir contraseñas** con otros docentes o personal
- **Cerrar sesión** al terminar de usar el sistema
- **Reportar inmediatamente** al Administrador si se detecta un acceso no autorizado
- **No imprimir o fotografiar** pantallas con datos sensibles de estudiantes

---

## 8. Preguntas Frecuentes

| Pregunta | Respuesta |
|----------|-----------|
| **¿Olvidé mi contraseña?** | Contacta al Administrador del Sistema para restablecerla |
| **¿Puedo modificar una alerta después de registrarla?** | No. Si necesitas corregir información, registra un seguimiento explicando la corrección |
| **¿Qué hago si un estudiante tiene alertas activas pero ya no está en mi grupo?** | Inicia un **Traspaso de Responsabilidad** desde el dashboard |
| **¿Cómo sé si un padre ya está vinculado?** | En el perfil del estudiante aparece el estado del vínculo familiar |
| **¿Puedo acceder desde mi celular?** | Sí, el sistema está diseñado para funcionar en dispositivos móviles |

---

## 9. Soporte Técnico

| Canal | Contacto |
|-------|----------|
| **Administrador del Sistema** | Contactar a través de la institución educativa |
| **Reporte de errores** | A través del Administrador del Sistema |

---

*Documento preparado para usuarios finales del sistema Alerta Temprana 360.*  
*Vigente a partir del Sprint 1 — 2026-05-21.*  
*Para uso interno de la institución educativa.*
