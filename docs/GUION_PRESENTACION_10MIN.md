# Guion de Presentación — Alerta Temprana 360
**Asignatura:** Gestión de Requisitos
**Duración:** 10 minutos exactos
**Fecha:** Martes 26 de mayo de 2026
**Equipo:** Joan Michael Murillo Sáenz · Iván  · Andrés Banderas Díaz

---

> **Nota de uso:**
> Cada sección tiene duración estimada. Los textos entre `[ ]` son indicaciones de acción (mostrar pantalla, cambiar slide). El orador puede parafrasear — **no leer literalmente**. Los tiempos son contados desde el inicio del video.
> **Ritmo recomendado:** 130–140 palabras por minuto.

---

## ─── PARTE 1 — IVÁN ─── (min 0:00 – 1:50)
### Tema: Introducción · Problema · Actores

---

**[0:00 — Slide portada con nombre del proyecto y logo]**

Buenas tardes. Mi nombre es Iván  y junto con Joan Michael Murillo y Andrés Banderas conformamos el equipo que les va a presentar **Alerta Temprana 360**.

Antes de entrar en detalles, una idea para que se queden con ella durante toda la presentación: **AT360 no es un formulario de reportes. Es un sistema de soporte a decisiones para la convivencia escolar**, construido sobre el modelo de alertas de la Secretaría de Educación del Distrito de Bogotá, y con privacidad de menores por diseño.

---

### [0:25] EL PROBLEMA

**[Slide: Puntos de dolor — fragmentación, reactividad, falta de trazabilidad]**

Identificamos cuatro puntos de dolor en las instituciones educativas:

- Los reportes de convivencia, accidentalidad y riesgo socioemocional viven en **papeles físicos** o sistemas aislados.
- La intervención es **reactiva** — se actúa cuando el daño ya ocurrió.
- No hay **trazabilidad** del seguimiento cuando un estudiante cambia de docente o de grado.
- El manejo de información sensible de menores **viola la Ley 1581 de 2012** si no se aísla técnicamente.

El sistema atiende seis módulos críticos definidos por la SED: **Abuso y Violencia, Accidentalidad Escolar, Conducta Suicida, Consumo de Sustancias Psicoactivas, Maternidad Temprana, y Trastornos de Aprendizaje**. Este último, además, recibe alertas generadas automáticamente por indicadores académicos silenciosos como notas cero o múltiples matrículas en la misma asignatura.

---

### [1:05] ACTORES DEL SISTEMA

**[Slide: Tabla de actores con niveles de acceso]**

Identificamos **siete actores** con niveles de acceso diferenciados mediante un modelo RBAC — Control de Acceso Basado en Roles:

- **Estudiante** y **Padre de Familia** — nivel 1, solo su propia información.
- **Docente** — nivel 2, solo alertas de su grupo.
- **Coordinador de Convivencia** — nivel 3, visibilidad completa de su sede y firma legal de alertas críticas.
- **Rector** — nivel 4, reportes y auditoría.
- **Administrador de Sistema** — nivel 5, gestión técnica.
- **Psicólogo / Orientador** — acceso solo por remisión explícita, nunca por grupo.

Cada actor está documentado bajo el estándar ISO/IEC/IEEE 29148. Ahora le paso la palabra a Joan, quien va a contarles cómo llevamos estos requisitos desde la primera reunión con el cliente hasta el MVP en producción.

---

---

## ─── PARTE 2 — JOAN ─── (min 1:50 – 7:00)
### Tema: Ingeniería de Requisitos · Metodología · Backlog · Trazabilidad · Control de Cambios · Stack

---

**[1:50 — Slide: Línea de tiempo del proyecto desde la primera reunión]**

Gracias Iván. Soy Joan Michael Murillo Sáenz, Scrum Master del equipo y líder de ingeniería de requisitos.

Mi parte cubre el corazón de esta materia: **cómo gestionamos requisitos desde la primera reunión con el cliente hasta el MVP**.

---

### [2:00] LEVANTAMIENTO Y ADQUISICIÓN DE REQUISITOS

**[Slide: Foto/esquema de la reunión de elicitación con el profesor-cliente]**

El proyecto comenzó con una **reunión estructurada de elicitación** donde el docente de la cátedra actuó como cliente y stakeholder principal. No llegamos en blanco: cada integrante preparó una sección.

- Andrés llevó preguntas de experiencia de usuario.
- Iván preparó las restricciones técnicas y los RNF iniciales.
- Yo llevé el flujo de negocio y el marco legal aplicable.

De esa sesión salieron las preguntas que cambiaron el rumbo del proyecto: *"¿Qué necesita ver un directivo en menos de 10 segundos?"* y *"¿Cómo se vincula un padre de familia sin acceso a la Registraduría?"*. Esas dos preguntas detonaron los requisitos RF-02 y RF-08, y nos llevaron a un **pivot estratégico**: el proyecto pasó de ser un sistema académico universitario a un sistema de convivencia escolar bajo el modelo SED.

Documentamos cada reunión en archivos de seguimiento — `AT360_reunion_cliente.md`, `AT360_equipo_interno.md` — para mantener la trazabilidad de cómo nacieron las decisiones.

---

### [2:50] ESPECIFICACIÓN — SRS ISO/IEC/IEEE 29148:2018

**[Slide: Extracto de la matriz de requisitos]**

Toda la especificación sigue el estándar **ISO/IEC/IEEE 29148:2018**. Definimos **11 requisitos funcionales y 6 no funcionales**.

De los funcionales, los más relevantes son:

- **RF-02:** Registro de alertas en los seis módulos SED.
- **RF-10:** Validación multinivel — checklist obligatorio, triage de criticidad, y firma digital del coordinador.
- **RF-11:** Confirmación Activa de Grupo cada 15 días — sin esta confirmación, el sistema bloquea el acceso del docente a los datos sensibles.

De los no funcionales, destaco los que están **verificados y cumplidos** en el MVP:

- **RNF-03 — Seguridad y Aislamiento:** Row-Level Security en base de datos, JWT con blacklist en PostgreSQL para invalidación instantánea. Verificado por **234 tests automatizados**.
- **RNF-05 — Usabilidad:** El directivo identifica la alerta más crítica del dashboard en menos de 10 segundos. Verificado por diseño del dashboard del Coordinador.
- **RNF-02 — Disponibilidad:** despliegue continuo en Railway con uptime medible — la aplicación está activa y accesible 24/7.

Quiero ser honesto con un RNF en particular: el **RNF-01 — 500ms con 10.000 usuarios concurrentes** no lo validamos con prueba de carga, y la razón es importante para la materia. El **diseño del código sí lo soporta** — arquitectura hexagonal sin estado y JWT stateless — pero la aplicación corre en **Railway Hobby tier con un solo worker**, que satura cerca de los 500 usuarios. Esto no es un fallo de diseño, es una **limitación de la infraestructura gratuita**. El plan accionable está documentado: correr **k6 local con gunicorn de 4 workers** para validar la lógica, o escalar a Railway Pro con réplicas (~20 USD/mes) para validar producción real. Identificar el gap, trazarlo a su causa y dejar plan de validación es **gestión de requisitos madura** — no afirmar lo que no probamos.

---

### [4:15] METODOLOGÍA — SCRUM + RUP + MoSCoW

**[Slide: Taiga — tablero del Sprint 2 con todas las HUs en Done]**

Adoptamos **Scrum** sobre **Taiga** con dos sprints completados — **Sprint 1** (39 SP: MVP funcional) y **Sprint 2** (26 SP: calidad y compliance). Del enfoque **RUP** incorporamos las fases de Inception, Elaboración y Construcción, y priorizamos el backlog con **MoSCoW** (Must/Should/Could/Won't Have).

**Modelado UML y validación de requisitos.** Cada HU se materializó en el diagrama UML de casos de uso documentado en `07_diagramas_uml.md` — **7 actores y 16 casos de uso en 4 paquetes**. Los escenarios de cada caso de uso se escribieron en **Gherkin (Given/When/Then)** como criterios de aceptación, y validamos con cuatro técnicas: **revisión por pares en cada Pull Request**, **Test-Driven Development** que convierte cada escenario Gherkin en test automatizado, **CI/CD que bloquea el merge si algún test falla**, y **sprint review con el cliente** al cierre de cada iteración.

---

### [4:55] STACK TECNOLÓGICO Y DECISIONES CLAVE

**[Slide: Diagrama domain → ports → application → adapters + ADRs]**

El stack es: **Django 6 + DRF + PostgreSQL en Neon**, desplegado en **Railway**, con **GitHub Actions** como CI/CD.

Las decisiones técnicas más importantes están registradas en ADRs:

- **ADR-002 — Arquitectura Hexagonal:** dominio puro aislado del framework. Si mañana cambiamos de PostgreSQL, solo cambia la capa de adaptadores. Los tests de dominio siguen pasando sin tocar nada.
- **ADR-001 — Sin Celery:** el escalamiento automático lo implementamos como un Django Management Command ejecutado por un Cron Job de Railway cada 30 minutos. Cumple los mismos criterios de aceptación que Celery, sin la complejidad ni el costo adicional de Redis.
- **ADR-004 — JWT con blacklist en PostgreSQL:** invalidación instantánea de sesiones sin depender de Redis.

Eso fue todo lo técnico que necesito explicar — Iván y Andrés mostrarán a continuación cómo se ven estas decisiones funcionando en la aplicación real.

---

### [5:35] CONTROL DE CAMBIOS Y MATRIZ DE TRAZABILIDAD

**[Slide: GitHub Flow — feature/HU-08 → PR #21 → main; Matriz de trazabilidad en pantalla]**

Este punto es central para una materia de gestión de requisitos.

**Flujo de cambios con Git:**
Cada HU vive en su propia rama `feature/HU-XX`. Los cambios entran a `main` exclusivamente por **Pull Request** con descripción de criterios de aceptación cubiertos, tests pasando en CI/CD, y revisión entre pares. Por ejemplo, el PR #21 de Iván implementó la HU-08 — Firma Digital del Coordinador — y se mergeó el 21 de mayo tras pasar **9 tests automatizados**. Ningún código entra a producción sin ese flujo.

**Matriz de Trazabilidad:**
Pero el control de cambios no termina en Git. Mantenemos una **Matriz de Trazabilidad Bidireccional** en el archivo `docs/MATRIZ_TRAZABILIDAD.md`. Esta matriz conecta cada requisito funcional con su HU, con sus archivos de código, con su archivo de tests y con su estado de validación. Por ejemplo:

> RF-10 → HU-08 → `application/use_cases/registrar_log_validacion.py` → `tests/hu08/` → **9 tests ✅**

De esa forma podemos demostrar que cada uno de los 11 requisitos funcionales fue **implementado, probado y validado** — y si en el futuro un requisito cambia, sabemos exactamente qué código y qué tests hay que actualizar.

**Total verificable:** 11 RF, 15 HUs, 7 ADRs, 234 tests pasando, 0 fallidos. Dos sprints cerrados.

Ahora Andrés e Iván les van a mostrar todo esto en vivo.

---

---

## ─── PARTE 3 — ANDRÉS ─── (min 7:00 – 9:00)
### Tema: Demo visual — Casos de Uso y Historias de Usuario en vivo

---

**[7:00 — Pantalla: navegador con la aplicación corriendo en Railway]**

Gracias Joan. Soy Andrés Banderas Díaz, diseñador de solución y responsable del frontend.

Voy a mostrarles la aplicación **corriendo en producción en Railway** con base de datos PostgreSQL en Neon. Estos son los casos de uso reales que Iván describió al inicio.

---

### [7:10] CASO DE USO — AUTENTICACIÓN Y DASHBOARD COORDINADOR (HU-01)

**[Mostrar: Login → Dashboard Coordinador]**

Esta es la pantalla de login. La autenticación usa **JWT con duración de 8 horas** y, si el coordinador necesita invalidar una sesión, la tabla `token_blacklist` la corta de inmediato.

Inicio sesión como Coordinador de Convivencia — el actor con más flujos relevantes.

Este es el **dashboard del Coordinador**. Cumple directamente el RNF-05: la alerta más crítica se identifica en menos de 10 segundos. Las alertas de Abuso y de Conducta Suicida aparecen primero, ordenadas por antigüedad. Vemos también escalamientos activos y vínculos OTP pendientes.

---

### [7:40] CASO DE USO — REGISTRO DE ALERTA SED + TRIAGE (HU-05, HU-07)

**[Navegar a: crear alerta → seleccionar módulo MOD-03 Conducta Suicida]**

Aquí ejecuto la **HU-05**: el docente crea una alerta y selecciona uno de los seis módulos SED. Al elegir Conducta Suicida, el **triage automático de la HU-07** clasifica la criticidad como `CRÍTICA` de inmediato, sin que el docente tenga que decidirlo.

---

### [8:00] CASO DE USO — CHECKLIST SED OBLIGATORIO (HU-06)

**[Mostrar: formulario con campos tiempo/modo/lugar/acciones inmediatas]**

Antes de continuar, el sistema obliga a completar el **checklist SED de la HU-06**: tiempo, modo, lugar y acciones inmediatas. El formulario no permite avanzar si están vacíos. Esta es la primera capa de validación del RF-10.

---

### [8:15] CASO DE USO — VINCULACIÓN OTP DE PADRE (HU-02)

**[Mostrar: generación de token OTP → URL de vinculación]**

La **HU-02** resuelve un requisito difícil: vincular padres sin acceso a la Registraduría. El sistema genera un **token SHA-256 de un solo uso, válido 72 horas**. La institución imprime ese enlace en una ficha física, la entrega en la reunión de padres, y al escanearlo el sistema asocia al padre con el estudiante e **invalida el token de inmediato**.

---

### [8:35] CASO DE USO — HISTORIAL 360 DEL ESTUDIANTE (HU-14)

**[Mostrar: vista de historial consolidado con cronología de alertas y seguimientos]**

Por último les muestro el **Historial 360 de la HU-14**: la vista consolidada de todas las alertas, seguimientos e intervenciones de un estudiante, ordenadas cronológicamente. Esta es la respuesta al punto de dolor inicial — la fragmentación de información. Aquí el coordinador ve toda la historia de un menor en una sola pantalla.

Le devuelvo la palabra a Iván para cerrar con un caso de uso clave.

---

---

## ─── PARTE 4 — IVÁN (cierre con demo) ─── (min 9:00 – 10:00)
### Tema: Demo HU-08 firma digital · Recapitulación

---

**[9:00 — Mostrar: pantalla de visto bueno del Coordinador con modal de PIN]**

Gracias Andrés. Para cerrar la demostración les muestro la **HU-08 — Visto Bueno del Coordinador**, que es uno de los flujos más sensibles del sistema.

---

### [9:05] CASO DE USO — FIRMA DIGITAL DEL COORDINADOR (HU-08)

**[Mostrar: lista de alertas pendientes de validación → modal de aprobación con PIN]**

Cuando una alerta crítica ya pasó el checklist y el triage automático, llega a esta bandeja del Coordinador. Antes de despachar la información a entidades externas como el ICBF o Comisarías de Familia, el Coordinador debe **firmar digitalmente**.

Al aprobar, el sistema pide el **PIN personal del coordinador**. El sistema toma todos los datos de la alerta, los firma con un hash SHA-256, y registra ese hash en el log de auditoría. Pueden verlo aquí en el log: **evento `ALERTA_VALIDADA`, correo del coordinador, hash de 64 caracteres**. Es evidencia legal inalterable de quién aprobó, cuándo, y sobre qué alerta exacta — cumplimiento directo de la Ley 1581.

---

### [9:30] RECAPITULACIÓN Y CIERRE

**[Slide final: GitHub Actions verde · 234 tests · 15 HUs en Taiga · matriz de trazabilidad]**

Para cerrar:

- **15 Historias de Usuario** implementadas y mergeadas en dos sprints.
- **234 tests automatizados** corriendo en cada push.
- **Matriz de trazabilidad bidireccional** desde la primera reunión hasta el MVP.
- **7 ADRs** justificando cada decisión técnica.
- Sistema **en producción** en Railway, accesible y operando.

**Alerta Temprana 360 no es solo un sistema. Es ingeniería de requisitos llevada hasta código que protege a niños y adolescentes antes de que nadie los haya escuchado todavía.**

Gracias.

**[Pantalla de cierre con nombre del equipo]**

---

---

## RESUMEN DE COBERTURA DE RÚBRICA (14 puntos del profesor)

| # | Punto de la rúbrica | Cubierto por | Minuto |
|:---:|---|---|:---:|
| 1 | **Descripción del problema y contexto** | Iván | 0:25 |
| 2 | **Identificación de actores involucrados** | Iván | 1:05 |
| 3 | **Requerimientos funcionales y no funcionales** | Joan | 2:50 |
| 4 | **Documentación y especificación** (SRS ISO/IEC/IEEE 29148) | Joan | 2:50 |
| 5 | **UML y diagramas de casos de uso** (16 UC en 4 paquetes + Gherkin) | Joan | 4:15 |
| 6 | **Aplicación de metodologías ágiles** (Scrum, MoSCoW) | Joan | 4:15 |
| 7 | **Product Backlog y Sprint Backlog** (Taiga, 2 sprints cerrados) | Joan | 4:15 |
| 8 | **Aplicación de RUP e iteración de procedimientos** (Inception/Elaboración/Construcción) | Joan | 4:15 |
| 9 | **Levantamiento y adquisición de requerimientos** (reunión cliente) | Joan | 2:00 |
| 10 | **Escenarios y casos de uso** (Gherkin + demos en vivo) | Joan + Andrés | 4:15 / 7:00 |
| 11 | **Técnicas de validación de requerimientos** (revisión PR, TDD, CI/CD, sprint review) | Joan | 4:15 |
| 12 | **Participación de usuarios** (cliente-profesor en elicitación y sprint review) | Joan | 2:00 |
| 13 | **Administración y control de cambios** (Git Flow + PR #21 + Matriz de Trazabilidad) | Joan | 5:35 |
| 14 | **Uso de repositorios o herramientas de gestión** (Taiga, GitHub, GitHub Actions, Railway) | Todos | Distribuido |
| Bonus | **Demo en vivo de HUs** (01, 05, 07, 06, 02, 14, 08) | Andrés + Iván | 7:00 – 9:30 |
| Bonus | **RNF-01 — análisis honesto del gap Railway Hobby** | Joan | 3:45 |

---

## DISTRIBUCIÓN DE TIEMPO

| Bloque | Persona | Duración | Acumulado |
|---|---|:---:|:---:|
| Introducción + problema + actores | **Iván** | 1:50 | 1:50 |
| Ingeniería de requisitos + RNF honesto + metodología + trazabilidad + stack | **Joan** | 5:10 | 7:00 |
| Demos visuales de HU-01, 05, 07, 06, 02, 14 | **Andrés** | 2:00 | 9:00 |
| Demo HU-08 + cierre | **Iván** | 1:00 | 10:00 |

> **Iván:** ~2:50 minutos en total (1:50 intro + 1:00 cierre con demo de HU-08). Su parte es **introducción + cierre + demostración sencilla**, sin la profundidad técnica del use case.
> **Joan:** 5:10 minutos — la parte más densa porque cubre toda la ingeniería de requisitos, la justificación honesta del RNF-01 frente al límite de Railway Hobby, y la matriz de trazabilidad.
> **Andrés:** 2:00 minutos — demos visuales en vivo de los casos de uso (mantener el ritmo, máximo 25 segundos por pantalla).

---

## NOTAS DE PRODUCCIÓN

1. **Grabación:** Pantalla compartida con cámara pequeña en esquina. Andrés graba la demo en vivo o pre-grabada si hay riesgo de falla de conexión a Railway.
2. **Orden de slides sugerido:**
   - Portada → Problema → Actores → Línea de tiempo del proyecto → Matriz de requisitos → Tablero Taiga → ADRs → GitHub Flow → Matriz de Trazabilidad → Demo en vivo → Cierre
3. **Plan B para demo:** Si Railway no responde en vivo, tener video grabado de la sesión de Andrés como respaldo.
4. **Ensayar una vez completo antes del martes** — los tiempos están medidos a ~135 palabras por minuto.
5. **RNFs cumplidos vs. no cumplidos:** Joan menciona honestamente:
   - ✅ **Cumplidos y verificados:** RNF-02 (disponibilidad Railway), RNF-03 (RLS + JWT blacklist con 234 tests) y RNF-05 (usabilidad dashboard 10 segundos).
   - ⚠️ **No verificado por límite de infraestructura, no de código:** RNF-01 (500ms con 10.000 usuarios). El diseño lo soporta — Railway Hobby tier no. Plan de validación documentado: **k6 local contra gunicorn con 4 workers** para medir lógica de aplicación, o **Railway Pro con réplicas múltiples** (~20 USD/mes) para medir en producción. Alternativa: reformular el RNF a *500ms con 100 usuarios concurrentes*, que sí es validable en el plan Hobby actual.
6. **Postura defensiva en preguntas del profesor:** Si pregunta por evidencia del RNF-01, responder en este orden: (a) reconocer que **no se ejecutó la prueba de carga real**, (b) explicar que la **causa raíz es de infraestructura**, no de diseño, y (c) presentar el **plan accionable** (k6 local, escalar a Pro, o reformular el umbral). Nunca afirmar el cumplimiento de un RNF que no validamos.

---

## ENTREGABLES OBLIGATORIOS (junto al video)

El profesor pide tres entregables además del video. Estos deben estar listos antes del martes 26 de mayo a las 6:00 PM y enviarse en el mismo mensaje que el link del video:

| Entregable | Detalle | Responsable |
|---|---|---|
| **1. Link del video** | Subir a YouTube como **"No listado"** (no público pero accesible con link) o Google Drive con permiso **"cualquiera con el enlace puede ver"**. Verificar en navegador incógnito antes de enviar. | Joan |
| **2. Link funcional de la aplicación** | URL de Railway en producción — ej. `https://alerta-temprana-360.up.railway.app/`. Verificar que el servidor está respondiendo el día de la entrega. | Iván |
| **3. Cuenta demo de administrador** | Usuario y contraseña con rol **Coordinador de Convivencia** o **Rector** (N3 o N4) para que el profesor verifique funcionalidad, navegación y coherencia. Crear cuenta dedicada de demo — no usar credenciales reales del equipo. | Joan / Iván |

### Plantilla de mensaje de entrega

```
Asunto: Sustentación final Gestión de Requisitos — Grupo Alerta Temprana 360

Profesor,

Adjuntamos los entregables de la sustentación final:

1. Video (≤10 min):    [link YouTube no listado o Drive público]
2. Aplicación:          https://alerta-temprana-360.up.railway.app/
3. Cuenta demo:
   - URL de login:      https://alerta-temprana-360.up.railway.app/auth/login/
   - Usuario:           demo.coordinador@ied.co
   - Contraseña:        [contraseña fuerte]
   - Rol:               Coordinador de Convivencia (Nivel 3)

Integrantes del grupo:
- Joan Michael Murillo Sáenz
- Iván Corredor
- Andrés Banderas Díaz

Repositorio: https://github.com/[org]/alerta-temprana-360
Documentación SRS: docs/documents_proyect/05_especificacion_requisitos.md
Matriz de trazabilidad: docs/MATRIZ_TRAZABILIDAD.md

Quedamos atentos a su retroalimentación.
```

### Checklist pre-envío (lista de verificación final)

- [ ] El video dura **≤ 10:00 minutos** (cronometrado).
- [ ] **Los tres integrantes hablan** en el video (Iván, Joan, Andrés).
- [ ] **Audio claro**, sin ruido de fondo, volumen parejo entre oradores.
- [ ] **Visualización clara** de slides, diagramas, tablas y demo de la app.
- [ ] El **link del video** se abre en navegador incógnito sin pedir login.
- [ ] La **app en Railway** responde — login funciona, dashboard carga.
- [ ] La **cuenta demo** existe en producción, tiene rol Coordinador y permite ver alertas.
- [ ] El mensaje al profesor incluye los **3 links/credenciales** completos.
- [ ] Enviado **antes del martes 26 de mayo a las 6:00 PM** (margen recomendado: enviar el lunes en la tarde para evitar problemas de conexión).
