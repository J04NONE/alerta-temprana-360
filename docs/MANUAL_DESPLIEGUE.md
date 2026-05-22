# Manual de Despliegue — Alerta Temprana 360

**Stack:** Django 6.0 + PostgreSQL (Neon) + Railway + GitHub Actions  
**Versión:** 2.0  
**Fecha:** 2026-05-21  
**Audiencia:** Administradores de TI, DevOps

---

## 1. Arquitectura de Despliegue

```
                    ┌─────────────────────────────┐
                    │        GitHub Repository     │
                    │  (Push → Deploy automático)  │
                    └──────────┬──────────────────┘
                               │ git push
                               ▼
                    ┌─────────────────────────────┐
                    │         Railway (Web)        │
                    │  ┌───────────────────────┐   │
                    │  │   Gunicorn (WSGI)     │   │
                    │  │   config.wsgi:app     │   │
                    │  │   Bind 0.0.0.0:$PORT  │   │
                    │  └───────────────────────┘   │
                    │  ┌───────────────────────┐   │
                    │  │  Cron Job (c/30 min)  │   │
                    │  │  check_escalamientos  │   │
                    │  └───────────────────────┘   │
                    └──────────┬──────────────────┘
                               │ DATABASE_URL
                               ▼
                    ┌─────────────────────────────┐
                    │      Neon (PostgreSQL)       │
                    │  ┌───────────────────────┐   │
                    │  │   neondb (producción) │   │
                    │  │   - Datos académicos  │   │
                    │  │   - Alertas SED       │   │
                    │  │   - Seguimientos      │   │
                    │  │   - Usuarios y roles  │   │
                    │  └───────────────────────┘   │
                    └─────────────────────────────┘
```

---

## 2. Pre-requisitos

- **Cuenta en GitHub** con el repositorio clonado
- **Cuenta en Railway** (plan gratuito o de pago)
- **Cuenta en Neon** (plan gratuito — 0.5 GB de almacenamiento)
- **Proyecto Django** configurado con `gunicorn`, `psycopg2-binary`, `django-cors-headers`, `djangorestframework-simplejwt`
- **Python 3.11+** y `pip` para builds

---

## 3. Configuración de Neon (Base de Datos)

### 3.1 Crear la base de datos

1. Ingresa a [console.neon.tech](https://console.neon.tech)
2. Crea un nuevo proyecto, la base de datos por defecto se llamará `neondb`
3. En la sección **Connection Details**, copia la cadena de conexión:
   ```
   postgresql://usuario:contraseña@ep-xxxx.us-east-2.aws.neon.tech/neondb?sslmode=require
   ```

### 3.2 Configurar el esquema

Railway ejecutará automáticamente las migraciones en el build. Si necesitas hacerlo manualmente:

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 3.3 Nota sobre Read Replicas

Neon soporta **branches** que funcionan como Read Replicas. Para dashboards de alta concurrencia (>1000 usuarios), se puede crear un branch de solo lectura:

```bash
# Desde la CLI de Neon
neon branch create --parent main --name replicaread
```

---

## 4. Configuración de Railway (Servidor Web)

### 4.1 Conectar el repositorio

1. Ve a [railway.app](https://railway.app) e inicia sesión con GitHub
2. Haz clic en **New Project** → **Deploy from GitHub repo**
3. Selecciona el repositorio `j04none/alerta-temprana-360`

### 4.2 Variables de Entorno

En la pestaña **Variables** del proyecto en Railway, configura las siguientes variables:

| Variable | Valor | Descripción |
|----------|-------|-------------|
| `DATABASE_URL` | `postgresql://user:pass@ep-xxx.neon.tech/neondb?sslmode=require` | Conexión a Neon |
| `SECRET_KEY` | `<string_aleatorio_seguro>` | Clave secreta de Django (generar con `python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'`) |
| `DEBUG` | `False` | Modo producción |
| `DJANGO_SETTINGS_MODULE` | `config.settings` | Módulo de configuración |
| `ALLOWED_HOSTS` | `.railway.app,localhost` | Hosts permitidos |

### 4.3 Build Command

```
python manage.py collectstatic --noinput && python manage.py migrate
```

Railway lo ejecuta automáticamente en cada despliegue.

### 4.4 Start Command

```
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120
```

Configurado en el archivo `Procfile` del repositorio:

```
web: gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120
```

### 4.5 Cron Job — Escalamiento Automático (HU-10)

Railway permite programar comandos periódicos mediante **Cron Jobs**:

1. En el dashboard de Railway, ve a tu proyecto
2. Agrega un **Cron Job** (ícono de reloj en el panel lateral)
3. Configura el comando y programación:

| Campo | Valor |
|-------|-------|
| **Command** | `python manage.py check_escalamientos` |
| **Schedule** | `*/30 * * * *` (cada 30 minutos) |

Este comando verifica las alertas activas sin seguimiento y las escala al nivel jerárquico superior según su criticidad. Es **idempotente**: si se ejecuta dos veces seguidas, no duplica los escalamientos.

> **Nota:** Los Cron Jobs en Railway heredan automáticamente las variables de entorno del proyecto (`DATABASE_URL`, `SECRET_KEY`, `DJANGO_SETTINGS_MODULE`, etc.). No es necesario configurarlas por separado.

### 4.6 Archivos de Configuración del Repositorio

El repositorio incluye los siguientes archivos que Railway lee automáticamente:

| Archivo | Propósito |
|---------|-----------|
| `Procfile` | Define los comandos de inicio del web service |
| `nixpacks.toml` | Configuración avanzada del build en Railway |
| `runtime.txt` | Versión de Python (`python-3.11.0`) |
| `requirements.txt` | Dependencias de Python |
| `start.sh` | Script alternativo de inicio (si se requiere) |

---

## 5. Pipeline CI/CD

### 5.1 GitHub Actions — Integración Continua

El repositorio incluye el archivo `.github/workflows/ci.yml` con tres jobs que se ejecutan en cada push a ramas `feature/*` y `main`:

| Job | Qué ejecuta | Cuándo corre |
|-----|-------------|:------------:|
| `domain-tests` | Tests puros de dominio con `python -m unittest` — sin Django, sin BD | Siempre |
| `integration-tests` | Tests de API con `python manage.py test` sobre SQLite en memoria | Siempre |
| `deploy` | Dispara el despliegue en Railway | Solo en `main` |

El job `deploy` depende de que `domain-tests` e `integration-tests` pasen. Si cualquiera falla, el despliegue no ocurre.

```
Developer: git push origin feature/HU-XX
    → GitHub Actions dispara ci.yml
    → job domain-tests: python -m unittest discover tests/
    → job integration-tests: python manage.py test
    → (si push es a main) job deploy: Railway redeploy
```

Para revisar el estado del pipeline: GitHub → pestaña **Actions** del repositorio.

### 5.2 Despliegue Automático en Railway

Railway detecta automáticamente los pushes a la rama `main` (disparado por el job `deploy` de GitHub Actions) y despliega una nueva versión:

```
job deploy (GitHub Actions)
    → Railway recibe el trigger
    → Railway clona el repositorio
    → Railway ejecuta el Build Command (collectstatic + migrate)
    → Railway inicia Gunicorn con el Start Command
    → Railway verifica health check
    → Nuevo despliegue activo (≈ 60-90 segundos)
```

### 5.3 Despliegue desde ramas

Para desplegar una rama específica manualmente:

```bash
# En el dashboard de Railway: Settings → Source → cambiar rama temporalmente
# O usando la CLI de Railway:
railway up --detach
```

El flag `--detach` permite lanzar el despliegue sin bloquear la terminal mientras Railway construye la imagen.

### 5.4 Rollback

En el dashboard de Railway, cada despliegue tiene un botón **Deploy Previous Version** para revertir cambios.

---

## 6. Verificación Post-Despliegue

### 6.1 Health Check

Railway verifica automáticamente que el puerto configurado responda. También puedes verificar manualmente:

```bash
curl https://tuproyecto.railway.app/api/v1/
# Debe retornar 200 OK (sin autenticación)
```

### 6.2 Verificar migraciones

```bash
curl https://tuproyecto.railway.app/admin/
# Debe mostrar el login de Django Admin
```

### 6.3 Verificar Cron Job

Revisa los logs del Cron Job en el dashboard de Railway:
- El job `check_escalamientos` debe ejecutarse cada 30 minutos
- En cada ejecución debe aparecer un log como: `"Verificadas X alertas activas, escaladas Y"`

---

## 7. Monitoreo y Logs

| Recurso | Propósito | Ubicación |
|---------|-----------|-----------|
| **Railway Logs** | Logs de aplicación web y Cron Job | Dashboard de Railway → Deployments → View Logs |
| **Neon Monitoring** | Uso de CPU, conexiones activas, almacenamiento | Console Neon → Monitoring |
| **Django Admin** | Revisión de datos desde interfaz web | `/admin/` |

---

## 8. URLs Públicas

| Servicio | URL |
|----------|-----|
| **Aplicación** | `https://<proyecto>.railway.app` |
| **Admin Django** | `https://<proyecto>.railway.app/admin/` |
| **API** | `https://<proyecto>.railway.app/api/v1/` |

---

## 9. Solución de Problemas Comunes

| Problema | Causa | Solución |
|----------|-------|----------|
| `FATAL: database "neondb" does not exist` | La base de datos no se ha creado en Neon | Crear el proyecto en Neon y configurar `DATABASE_URL` |
| `relation does not exist` | Migraciones pendientes | Ejecutar `python manage.py migrate` o verificar Build Command |
| `Connection refused` | Neon bloquea la IP de Railway | En Neon Console → Settings → IP Allowlist → Allow all (o agregar IP de Railway) |
| `HINT: This error is being caused by other users accessing the same database` | Sesiones colgadas en la base de datos de tests | En Railway, reiniciar el proyecto desde el dashboard |
| Build falla con `ModuleNotFoundError` | Falta una dependencia en `requirements.txt` | Agregar la dependencia y hacer push |
| Cron Job no se ejecuta | Configuración incorrecta del schedule | Verificar la expresión cron en el dashboard de Railway |

---

*Documento actualizado al cierre del Sprint 2 — 2026-05-21.*  
*Para actualizar la configuración de producción, contactar al Administrador de TI.*
