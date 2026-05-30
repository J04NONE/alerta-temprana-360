"""
Pruebas de rendimiento — Alerta Temprana 360
============================================
Valida:
  RNF-01: < 500ms bajo 10,000 usuarios concurrentes
  RNF-04: Sin degradación en picos de demanda

Metodología:
  AT360StepLoadShape escala de 10 → 100 → 500 → 1.000 → 5.000 → 10.000 usuarios
  en etapas de 2 minutos. El listener events.quitting evalúa los umbrales
  RNF-01 al finalizar y devuelve exit code 1 si se violan.

Ejecución (smoke test — 30s):
  locust -f tests/performance/locustfile.py --headless
    --host https://web-production-ee86d.up.railway.app
    --users 10 --spawn-rate 2 --run-time 30s
    --html tests/performance/reporte_smoke.html

Ejecución (RNF-01 completo — StepLoadShape, ~12 min):
  locust -f tests/performance/locustfile.py --headless
    --host https://web-production-ee86d.up.railway.app
    --html tests/performance/reporte_rnf01.html
    --csv  tests/performance/rnf01

Ref: docs/documents_proyect/03_matriz_requisitos.md
"""
import logging

from locust import HttpUser, LoadTestShape, task, between, events

from tests.performance.config import (
    LOAD_STAGES,
    RNF01_MAX_AVG_MS,
    RNF01_MAX_P95_MS,
    RNF01_MAX_FAIL_PCT,
    CREDS_ADMIN,
    CREDS_COORD,
    CREDS_DOCENTE,
)

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════
# FORMA DE CARGA — Step Load hasta 10,000 usuarios
# ══════════════════════════════════════════════════════
class AT360StepLoadShape(LoadTestShape):
    """
    Escala progresivamente según LOAD_STAGES hasta el objetivo
    de 10,000 usuarios concurrentes (RNF-01).

    Cada etapa dura 2 minutos para que las métricas se estabilicen
    antes de pasar a la siguiente fase de carga.
    """

    def tick(self):
        run_time = self.get_run_time()
        for (duration, users, spawn_rate) in LOAD_STAGES:
            if run_time < duration:
                return (users, spawn_rate)
        return None  # Detiene el test al completar todas las etapas


# ══════════════════════════════════════════════════════
# MIXIN — Autenticación JWT reutilizable
# ══════════════════════════════════════════════════════
class JWTAuthMixin:
    """
    Obtiene el token JWT en on_start vía POST /api/token/.
    Las subclases definen `_credentials` con 'email' y 'password'.
    """

    _credentials: dict

    def on_start(self):
        resp = self.client.post(
            "/api/token/",
            json=self._credentials,
            name="/api/token/ [login]",
        )
        if resp.status_code == 200:
            self.token = resp.json().get("access", "")
        else:
            logger.warning(
                "Login fallido para %s — HTTP %s",
                self._credentials["email"],
                resp.status_code,
            )
            self.token = ""

    def auth(self) -> dict:
        """Header Authorization con Bearer token."""
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}


# ══════════════════════════════════════════════════════
# USUARIO 1 — AdminTI (10% de la carga)
# Flujos: generar OTP (HU-02), listar docentes, dashboard
# ══════════════════════════════════════════════════════
class AdminTIUser(JWTAuthMixin, HttpUser):
    """
    Simula al Administrador de TI.
    Peso 1 = ~10% de la carga total.
    Cubre RNF-01 en endpoints de gestión y OTP (HU-02).
    Dashboard: /api/v1/dashboard/admin/ (rol AdminTI requerido).
    """

    weight = 1
    wait_time = between(2, 5)
    _credentials = CREDS_ADMIN

    @task(3)
    def listar_docentes(self):
        self.client.get(
            "/api/v1/usuarios/docentes/",
            headers=self.auth(),
            name="/api/v1/usuarios/docentes/",
        )

    @task(2)
    def generar_otp(self):
        """POST /api/v1/vinculos/generar-otp/ — flujo crítico HU-02."""
        # estudiante_id=5 es Estudiante Demo en la BD local seed
        self.client.post(
            "/api/v1/vinculos/generar-otp/",
            json={"estudiante_id": 5},
            headers=self.auth(),
            name="/api/v1/vinculos/generar-otp/",
        )

    @task(1)
    def dashboard_admin(self):
        self.client.get(
            "/api/v1/dashboard/admin/",
            headers=self.auth(),
            name="/api/v1/dashboard/admin/",
        )


# ══════════════════════════════════════════════════════
# USUARIO 2 — Coordinador (90% de la carga)
# Flujos: listar alertas (nivel >= 3), detalle alerta, dashboard coordinador
# Nota: AlertaListView requiere nivel_acceso >= COORDINADOR (3)
# ══════════════════════════════════════════════════════
class CoordinadorUser(JWTAuthMixin, HttpUser):
    """
    Simula Coordinadores — el rol operativo más activo en el sistema.
    Peso 9 = ~90% de la carga total.
    Cubre RNF-01 en los endpoints de alertas (RF-02, RF-05, RF-08).
    Dashboard: /api/v1/dashboard/coordinador/ (nivel >= 3 requerido).
    """

    weight = 9
    wait_time = between(1, 3)
    _credentials = CREDS_COORD

    @task(4)
    def listar_alertas(self):
        """GET /api/v1/alertas/ — consulta más frecuente (requiere nivel >= 3)."""
        self.client.get(
            "/api/v1/alertas/",
            headers=self.auth(),
            name="/api/v1/alertas/",
        )

    @task(3)
    def detalle_alerta(self):
        """GET /api/v1/alertas/1/ — consulta de seguimiento (RF-08)."""
        self.client.get(
            "/api/v1/alertas/1/",
            headers=self.auth(),
            name="/api/v1/alertas/[id]/",
        )

    @task(2)
    def dashboard_coordinador(self):
        self.client.get(
            "/api/v1/dashboard/coordinador/",
            headers=self.auth(),
            name="/api/v1/dashboard/coordinador/",
        )


# ══════════════════════════════════════════════════════
# EVALUACIÓN RNF AL FINALIZAR EL TEST
# ══════════════════════════════════════════════════════
@events.quitting.add_listener
def evaluar_rnf(environment, **kwargs):
    """
    Evalúa los umbrales RNF-01 al terminar la prueba.
    Exit code 1 si se viola algún umbral — integrable en CI.

    RNF-01: avg < 500ms, p95 < 800ms, errores < 1%
    """
    stats = environment.stats.total
    violations = []

    fail_pct = stats.fail_ratio * 100
    avg_ms   = stats.avg_response_time
    p95_ms   = stats.get_response_time_percentile(0.95)

    if fail_pct > RNF01_MAX_FAIL_PCT:
        violations.append(
            f"RNF-01 VIOLADO — Tasa de error: {fail_pct:.1f}% "
            f"(máx: {RNF01_MAX_FAIL_PCT}%)"
        )
    if avg_ms > RNF01_MAX_AVG_MS:
        violations.append(
            f"RNF-01 VIOLADO — Tiempo promedio: {avg_ms:.0f}ms "
            f"(máx: {RNF01_MAX_AVG_MS}ms)"
        )
    if p95_ms > RNF01_MAX_P95_MS:
        violations.append(
            f"RNF-01 VIOLADO — p95: {p95_ms:.0f}ms "
            f"(máx: {RNF01_MAX_P95_MS}ms)"
        )

    if violations:
        for msg in violations:
            logger.error(msg)
        logger.error(
            "RESUMEN FINAL: avg=%dms | p95=%dms | errores=%.1f%% | requests=%d",
            avg_ms, p95_ms, fail_pct, stats.num_requests,
        )
        environment.process_exit_code = 1
    else:
        logger.info(
            "RNF-01 CUMPLIDO ✓ | avg=%dms | p95=%dms | errores=%.1f%% | requests=%d",
            avg_ms, p95_ms, fail_pct, stats.num_requests,
        )
        environment.process_exit_code = 0
