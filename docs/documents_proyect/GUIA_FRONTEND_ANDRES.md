# Guía Frontend — Andrés Banderas Díaz
## Cómo conectar los templates al API y configurar el entorno

> **Para quién:** Andrés — Diseñador de Solución (UI/UX)  
> **Fecha:** 2026-05-20  
> **Tiempo estimado de lectura:** 15 minutos

---

## 1. Configuración del entorno (hazlo primero)

### 1.1 El archivo `.env`

Pídele a Michael el archivo `.env` por privado (por WhatsApp). **Nunca lo pidas ni lo compartas por GitHub. GITIGNORE**

Colócalo en la raíz del proyecto:

```
alerta-temprana-360/
├── .env          ← aquí va el archivo
├── manage.py
├── config/
└── at360/
```

El archivo tiene esta estructura:

```env
DATABASE_URL=postgresql://usuario:password@host.neon.tech/neondb?sslmode=require
SECRET_KEY=una-clave-secreta-larga
DEBUG=True
ALLOWED_HOSTS=*
```

> ⚠️ **IMPORTANTE:** `.env` está en `.gitignore`. Si corres `git status` y lo ves como "untracked", **NO lo agregues**. Si lo subes a GitHub, las credenciales de la base de datos quedan expuestas públicamente. AQUI ES DONDE BRINCA GITGUARDIAN

### 1.2 Activar el entorno virtual y correr el servidor

```powershell
# 1. Activar entorno virtual (Windows PowerShell)
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1

# 2. Correr el servidor
python manage.py runserver
```

Abre el navegador en `http://127.0.0.1:8000/` — deberías ver la página de login.

### 1.3 ¿Qué es Neon y por qué importa?

**Neon** es la base de datos PostgreSQL del proyecto. Está en la nube — no es SQLite local.

- **Tú NO necesitas entrar a Neon directamente.** Solo necesitas el `.env`.
- Cuando el servidor Django corre, se conecta automáticamente a Neon con la `DATABASE_URL`.
- Si ves este error → `django.db.OperationalError: connection refused` — es porque el `.env` está mal o falta.
- Los datos que creas con el servidor de desarrollo van a la misma base de datos que usa el equipo.

---

## 2. Cómo funciona la autenticación JWT

El proyecto **no usa formularios Django tradicionales** — usa **JSON Web Tokens (JWT)**. Esto significa:

1. El usuario hace login → el servidor devuelve un `access_token` y un `refresh_token`.
2. El `access_token` se guarda en el navegador (localStorage).
3. Cada llamada al API lleva ese token en el header `Authorization`.
4. El token expira → se renueva con el `refresh_token`.

```
Usuario → POST /api/token/ {email, password}
Servidor → {access: "eyJ...", refresh: "eyJ..."}
Navegador → guarda en localStorage
Navegador → próximas llamadas llevan "Authorization: Bearer eyJ..."
```

### Función base de autenticación (copia esto en tu JS)

```javascript
// ============================================================
// auth.js — funciones de autenticación JWT
// ============================================================

const API_BASE = 'http://127.0.0.1:8000';

// Login: obtiene los tokens y los guarda
async function login(email, password) {
    const res = await fetch(`${API_BASE}/api/token/`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({email, password}),
    });

    if (!res.ok) {
        throw new Error('Credenciales incorrectas');
    }

    const data = await res.json();
    localStorage.setItem('access_token', data.access);
    localStorage.setItem('refresh_token', data.refresh);
    return data;
}

// Obtiene el header de autorización
function authHeader() {
    const token = localStorage.getItem('access_token');
    return {'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json'};
}

// Renueva el token cuando expira
async function refreshToken() {
    const refresh = localStorage.getItem('refresh_token');
    const res = await fetch(`${API_BASE}/api/token/refresh/`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({refresh}),
    });

    if (!res.ok) {
        // Sesión expirada — redirigir al login
        localStorage.clear();
        window.location.href = '/';
        return;
    }

    const data = await res.json();
    localStorage.setItem('access_token', data.access);
}

// Logout
function logout() {
    localStorage.clear();
    window.location.href = '/';
}
```

---

## 3. Conectar cada template al API

### 3.1 `registration/login.html` → `POST /api/token/`

**Qué hace:** Autentica al usuario y redirige según su rol.

```javascript
// En tu login.html, dentro de <script>
document.getElementById('form-login').addEventListener('submit', async (e) => {
    e.preventDefault();

    const email    = document.getElementById('email').value;
    const password = document.getElementById('password').value;

    try {
        const data = await login(email, password);

        // El JWT contiene el rol del usuario (decodifica el payload)
        const payload = JSON.parse(atob(data.access.split('.')[1]));
        const rol = payload.rol; // 'Docente', 'Coordinador', 'AdminTI', etc.

        // Redirigir según el rol
        if (rol === 'AdminTI') {
            window.location.href = '/admin/usuarios/';
        } else if (rol === 'Docente' || rol === 'Coordinador') {
            window.location.href = '/alertas/registrar/';
        } else {
            mostrarError('Rol sin acceso a esta interfaz.');
        }

    } catch (err) {
        mostrarError('Correo o contraseña incorrectos.');
    }
});

function mostrarError(msg) {
    document.getElementById('error-msg').textContent = msg;
    document.getElementById('error-msg').style.display = 'block';
}
```

**HTML mínimo del formulario:**
```html
<form id="form-login">
    <input type="email" id="email" placeholder="Correo institucional" required>
    <input type="password" id="password" placeholder="Contraseña" required>
    <p id="error-msg" style="display:none; color:red;"></p>
    <button type="submit">Ingresar</button>
</form>
```

---

### 3.2 `dashboard/teacher_management.html` → `POST /api/v1/usuarios/`

**Quién accede:** Solo AdminTI (nivel_acceso = 5)  
**Qué hace:** Registra un nuevo Docente en el sistema.

**Endpoint:**
```
POST http://127.0.0.1:8000/api/v1/usuarios/
Authorization: Bearer <token>
Content-Type: application/json

{
    "correo": "nuevo.docente@ied.co",
    "nombre_completo": "Carlos Rodríguez",
    "sede_id": 1,
    "rol": "Docente"
}
```

**Respuesta exitosa (201):**
```json
{
    "id": 5,
    "correo": "nuevo.docente@ied.co",
    "nombre_completo": "Carlos Rodríguez",
    "rol": "Docente",
    "nivel_acceso": 2
}
```

**JavaScript para el formulario:**
```javascript
document.getElementById('form-crear-docente').addEventListener('submit', async (e) => {
    e.preventDefault();

    const payload = {
        correo:          document.getElementById('correo').value,
        nombre_completo: document.getElementById('nombre').value,
        sede_id:         parseInt(document.getElementById('sede').value),
        rol:             'Docente',
    };

    const res = await fetch(`${API_BASE}/api/v1/usuarios/`, {
        method: 'POST',
        headers: authHeader(),
        body: JSON.stringify(payload),
    });

    if (res.status === 201) {
        const docente = await res.json();
        mostrarExito(`Docente ${docente.nombre_completo} registrado correctamente.`);
        e.target.reset();
    } else if (res.status === 400) {
        const errores = await res.json();
        mostrarError(JSON.stringify(errores));
    } else if (res.status === 403) {
        mostrarError('No tienes permiso para registrar docentes.');
    } else if (res.status === 401) {
        await refreshToken();
        // Reintentar
    }
});
```

**Errores posibles:**
| Código | Causa | Mostrar al usuario |
|---|---|---|
| 400 | Correo duplicado o campo inválido | Mensaje del servidor |
| 401 | Token expirado | Redirigir al login |
| 403 | No es AdminTI | "Sin permiso" |

---

### 3.3 `auth/generate_otp.html` → `POST /api/v1/vinculos/generar-otp/`

**Quién accede:** Solo AdminTI  
**Qué hace:** Genera un token OTP para que un padre se registre.

**Endpoint:**
```
POST http://127.0.0.1:8000/api/v1/vinculos/generar-otp/
Authorization: Bearer <token>
Content-Type: application/json

{
    "estudiante_id": 42
}
```

**Respuesta exitosa (201):**
```json
{
    "token": "a3f8b2c1...",
    "estudiante_id": 42,
    "valid_until": "2026-05-23T20:54:00Z"
}
```

**JavaScript:**
```javascript
document.getElementById('form-generar-otp').addEventListener('submit', async (e) => {
    e.preventDefault();

    const estudianteId = parseInt(document.getElementById('estudiante_id').value);

    const res = await fetch(`${API_BASE}/api/v1/vinculos/generar-otp/`, {
        method: 'POST',
        headers: authHeader(),
        body: JSON.stringify({estudiante_id: estudianteId}),
    });

    if (res.status === 201) {
        const data = await res.json();
        // Mostrar el token para que el admin se lo comparta al padre
        document.getElementById('resultado-token').textContent = data.token;
        document.getElementById('resultado-vigencia').textContent =
            `Válido hasta: ${new Date(data.valid_until).toLocaleString('es-CO')}`;
        document.getElementById('resultado').style.display = 'block';
    } else {
        mostrarError('Error generando el OTP.');
    }
});
```

> ⚠️ El token OTP solo se muestra **una vez**. El admin debe copiarlo y enviarlo al padre por un canal seguro. El sistema nunca lo vuelve a mostrar (solo guarda el hash SHA-256).

---

### 3.4 `auth/parent_registration.html` → `POST /api/v1/vinculos/registro-padre/`

**Quién accede:** Público — el padre llega con el token OTP  
**Qué hace:** Registra al padre y lo vincula al estudiante.

**Endpoint:**
```
POST http://127.0.0.1:8000/api/v1/vinculos/registro-padre/
(Sin Authorization — el OTP es la autenticación)
Content-Type: application/json

{
    "token": "a3f8b2c1...",
    "correo": "padre@gmail.com",
    "nombre_completo": "Carlos Rodríguez",
    "sede_id": 1
}
```

**Respuesta exitosa (201):**
```json
{
    "access": "eyJ...",
    "refresh": "eyJ...",
    "padre": {
        "id": 7,
        "correo": "padre@gmail.com",
        "rol": "Padre",
        "nivel_acceso": 1,
        "estudiante_id": 42
    }
}
```

**JavaScript:**
```javascript
document.getElementById('form-registro-padre').addEventListener('submit', async (e) => {
    e.preventDefault();

    const payload = {
        token:           document.getElementById('otp-token').value.trim(),
        correo:          document.getElementById('correo').value,
        nombre_completo: document.getElementById('nombre').value,
        sede_id:         1,  // o un select si hay varias sedes
    };

    const res = await fetch(`${API_BASE}/api/v1/vinculos/registro-padre/`, {
        method: 'POST',
        // ojo: sin authHeader() — esta ruta es pública
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload),
    });

    if (res.status === 201) {
        const data = await res.json();
        // Guardar tokens y redirigir al dashboard del padre
        localStorage.setItem('access_token', data.access);
        localStorage.setItem('refresh_token', data.refresh);
        mostrarExito(`Bienvenido, ${data.padre.correo}. Registro exitoso.`);
        // window.location.href = '/dashboard/padre/';
    } else if (res.status === 400) {
        const err = await res.json();
        // Posibles mensajes: "Token inválido", "Token vencido", "Token ya utilizado"
        mostrarError(err.detail || 'Error en el registro.');
    }
});
```

**Errores posibles y mensajes para el usuario:**
| Mensaje del API | Mostrar al usuario |
|---|---|
| `"Token inválido"` | "El código OTP no es correcto. Contacta al administrador." |
| `"Token vencido"` | "El código OTP expiró (válido 72h). Solicita uno nuevo." |
| `"Token ya utilizado"` | "Este código ya fue usado. Contacta al administrador." |

---

### 3.5 `dashboard/alert_registration.html` → `POST /api/v1/alertas/registrar/`

**Quién accede:** Docente o Coordinador  
**Qué hace:** Registra una alerta de riesgo para un estudiante.

**Endpoint:**
```
POST http://127.0.0.1:8000/api/v1/alertas/registrar/
Authorization: Bearer <token>
Content-Type: application/json

{
    "modulo": "MOD-01",
    "descripcion": "El estudiante presentó señales de abuso físico...",
    "estudiante_id": 42
}
```

**Respuesta exitosa (201):**
```json
{
    "id": 3,
    "modulo": "MOD-01",
    "nivel_riesgo": "critico",
    "estado": "activa",
    "timestamp": "2026-05-20T20:54:00Z"
}
```

**JavaScript con indicador visual de criticidad:**
```javascript
const MODULOS = {
    'MOD-01': 'Abuso y Violencia',
    'MOD-02': 'Accidentalidad Escolar',
    'MOD-03': 'Conducta Suicida',
    'MOD-04': 'Consumo de SPA',
    'MOD-05': 'Maternidad/Paternidad Tempranas',
    'MOD-06': 'Trastornos de Aprendizaje',
};

const NIVEL_COLOR = {
    'critico': '#dc2626',   // rojo
    'alto':    '#ea580c',   // naranja
    'medio':   '#ca8a04',   // amarillo
};

document.getElementById('form-alerta').addEventListener('submit', async (e) => {
    e.preventDefault();

    const payload = {
        modulo:        document.getElementById('modulo').value,
        descripcion:   document.getElementById('descripcion').value,
        estudiante_id: parseInt(document.getElementById('estudiante_id').value),
    };

    const res = await fetch(`${API_BASE}/api/v1/alertas/registrar/`, {
        method: 'POST',
        headers: authHeader(),
        body: JSON.stringify(payload),
    });

    if (res.status === 201) {
        const alerta = await res.json();

        // Mostrar el nivel de riesgo calculado automáticamente
        const badge = document.getElementById('nivel-riesgo-badge');
        badge.textContent = alerta.nivel_riesgo.toUpperCase();
        badge.style.backgroundColor = NIVEL_COLOR[alerta.nivel_riesgo];
        badge.style.display = 'inline-block';

        mostrarExito(`Alerta #${alerta.id} registrada. Nivel: ${alerta.nivel_riesgo}.`);
        e.target.reset();

    } else if (res.status === 400) {
        const err = await res.json();
        mostrarError(err.descripcion?.[0] || err.modulo?.[0] || 'Datos inválidos.');
    } else if (res.status === 403) {
        mostrarError('Solo docentes y coordinadores pueden registrar alertas.');
    } else if (res.status === 401) {
        await refreshToken();
    }
});
```

**HTML del selector de módulos:**
```html
<select id="modulo" required>
    <option value="">Selecciona un módulo SED...</option>
    <option value="MOD-01">🔴 Abuso y Violencia</option>
    <option value="MOD-02">🟠 Accidentalidad Escolar</option>
    <option value="MOD-03">🔴 Conducta Suicida</option>
    <option value="MOD-04">🟠 Consumo de SPA</option>
    <option value="MOD-05">🟡 Maternidad/Paternidad Tempranas</option>
    <option value="MOD-06">🟡 Trastornos de Aprendizaje</option>
</select>
<span id="nivel-riesgo-badge" style="display:none; color:white; padding:4px 8px; border-radius:4px;"></span>
```

---

## 4. Manejo de errores — patrón general

Usa esta función en todas las páginas para manejar respuestas del API uniformemente:

```javascript
async function apiCall(url, method, body = null) {
    const options = {
        method,
        headers: authHeader(),
    };
    if (body) options.body = JSON.stringify(body);

    let res = await fetch(url, options);

    // Token expirado → renovar y reintentar una vez
    if (res.status === 401) {
        await refreshToken();
        options.headers = authHeader();
        res = await fetch(url, options);
    }

    return res;
}

// Uso:
const res = await apiCall(`${API_BASE}/api/v1/alertas/registrar/`, 'POST', payload);
```

---

## 5. HUs pendientes de Andrés — Estado real

### HU-14 — Consultar Historial 360 del Estudiante (In progress)

**Estado:** En progreso — el backend aún no tiene el endpoint.

**Endpoint que va a necesitar (pendiente de implementación):**
```
GET /api/v1/estudiantes/<estudiante_id>/historial/
Authorization: Bearer <token>
```

**Qué hacer mientras tanto:** Construye la vista con datos dummy (hardcoded en JS) para tener la UI lista. Cuando Michael implemente el endpoint, solo cambias los datos estáticos por el `fetch()`.

```javascript
// Datos dummy mientras el endpoint no existe
const historialDummy = [
    {id: 1, modulo: 'MOD-01', nivel_riesgo: 'critico', estado: 'activa',  timestamp: '2026-05-10T10:00:00Z'},
    {id: 2, modulo: 'MOD-04', nivel_riesgo: 'alto',    estado: 'cerrada', timestamp: '2026-04-20T14:30:00Z'},
];

// Cuando el endpoint esté listo, reemplaza esto:
// const res = await apiCall(`${API_BASE}/api/v1/estudiantes/42/historial/`, 'GET');
// const historial = await res.json();

renderHistorial(historialDummy);
```

**Lo que debe mostrar:**
- Lista de alertas del estudiante (módulo, fecha, estado, nivel de riesgo)
- Intervenciones registradas en la bitácora (HU-09 — Iván lo está implementando)
- Timeline visual de eventos

---

### HU-03 — Confirmación Activa de Vigencia de Grupo

> ⚠️ **Andrés, no te preocupes por esta HU ahora. Está bloqueada y es de Sprint 2.**

**¿Por qué no puedes avanzar en HU-03?**

Revisando Taiga en detalle, HU-03 tiene estas características:

| Campo | Valor |
| --- | --- |
| Sprint | **Sprint 2** (no Sprint 1) |
| Prioridad | Should Have |
| Estado | New — sin tareas creadas |
| Bloqueada | HU-12 (Carga Masiva CSV) |

**La HU-03 requiere backend que no existe todavía:**

La historia describe un modelo `TeacherCourse` con campos `valid_until` y `last_verified_at` que controla si un docente tiene acceso vigente a sus estudiantes. Ese modelo viene de **HU-12 — Carga Masiva de Datos Académicos (CSV)**, que establece toda la relación docente-estudiante. Sin HU-12, no hay tabla de asignaciones, no hay `valid_until`, y no hay nada que confirmar.

**Flujo bloqueado:**

```text
HU-12 (CSV Masivo) → crea TeacherCourse con valid_until
       ↓
HU-03 (Confirmación) → docente confirma cada 15 días que su lista es correcta
       ↓
HU-09 (Bitácora) → registra la confirmación como intervención
```

**Lo que sí puedes hacer ahora en HU-03:** Nada — espera a que Iván implemente HU-12. Cuando esté lista, Michael creará las tareas backend y tú harás el frontend de confirmación.

**Resumen ejecutivo:** Tienes **1 HU activa real** — HU-14. Todo lo demás está bloqueado o es Sprint 2.

---

## 6. Checklist antes de hacer commit

- [ ] ¿El archivo `.env` **NO** está incluido en los archivos que vas a commitear?
- [ ] ¿Los tokens JWT se guardan en `localStorage`, no en el código fuente?
- [ ] ¿Las URLs del API usan `http://127.0.0.1:8000` para desarrollo (no hardcoded en producción)?
- [ ] ¿Los mensajes de error del servidor se muestran al usuario de forma legible?
- [ ] ¿El selector de módulos SED usa exactamente los códigos `MOD-01` a `MOD-06`?

---

## 7. Cómo probar que el API funciona (sin tu template)

Antes de escribir JS, verifica que el endpoint responde correctamente usando **curl** o cualquier cliente REST:

```powershell
# 1. Login — obtener token
$body = '{"email":"docente@ied.co","password":"Docente1234!"}'
$res = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/token/" -Method POST -Body $body -ContentType "application/json"
$token = ($res.Content | ConvertFrom-Json).access

# 2. Registrar alerta
$alerta = '{"modulo":"MOD-01","descripcion":"Descripción de prueba suficientemente larga.","estudiante_id":1}'
Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/v1/alertas/registrar/" -Method POST -Body $alerta -ContentType "application/json" -Headers @{Authorization="Bearer $token"}
```

O usa **Postman** / **Bruno** con las mismas URLs y headers.

---

*Documento creado por Michael para Andrés — Sprint 1 · Alerta Temprana 360 · 2026-05-20*
