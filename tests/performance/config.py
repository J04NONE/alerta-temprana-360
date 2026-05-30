"""
Configuración de pruebas de rendimiento — Alerta Temprana 360
Umbrales derivados de docs/documents_proyect/03_matriz_requisitos.md

Modo local: se sobreescribe automáticamente en CI con Railway.
"""

# ──────────────────────────────────────────────────────
# Entorno: por defecto localhost para pruebas locales
# ──────────────────────────────────────────────────────
BASE_URL = "http://localhost:8000"

# ──────────────────────────────────────────────────────
# RNF-01: El sistema debe responder en menos de 500ms
#         bajo una carga de hasta 10,000 usuarios concurrentes
# ──────────────────────────────────────────────────────
RNF01_MAX_AVG_MS    = 500    # tiempo de respuesta promedio máximo
RNF01_MAX_P95_MS    = 800    # p95 máximo (margen 60% sobre RNF-01)
RNF01_MAX_FAIL_PCT  = 1.0    # tasa de error máxima en %

# ──────────────────────────────────────────────────────
# RNF-04: Elasticidad — sin degradación en picos
# Se evalúa comparando p95 entre etapas del step test
# ──────────────────────────────────────────────────────
RNF04_MAX_DEGRADATION_PCT = 20  # aumento máximo de p95 permitido entre etapas

# ──────────────────────────────────────────────────────
# Etapas de carga — AT360StepLoadShape
# Escala progresivamente hasta el objetivo RNF-01 (10,000 usuarios)
# Cada etapa dura 2 minutos para estabilizar métricas
# ──────────────────────────────────────────────────────
LOAD_STAGES = [
    # (duración_acumulada_segundos, usuarios, spawn_rate)
    (120,    10,     2),    # Etapa 1 — warm-up: 10 usuarios
    (240,    100,    10),   # Etapa 2 — carga baja: 100 usuarios
    (360,    500,    50),   # Etapa 3 — carga media: 500 usuarios
    (480,    1_000,  100),  # Etapa 4 — carga alta: 1,000 usuarios
    (600,    5_000,  200),  # Etapa 5 — pico: 5,000 usuarios
    (720,    10_000, 500),  # Etapa 6 — pico máximo RNF-01: 10,000 usuarios
]

# ──────────────────────────────────────────────────────
# Credenciales de prueba — coinciden con scripts/seed_demo.py
# ──────────────────────────────────────────────────────
CREDS_ADMIN   = {"email": "admin@ied.co",              "password": "Demo1234!"}
CREDS_DOCENTE = {"email": "docente@ied.co",            "password": "Demo1234!"}
CREDS_COORD   = {"email": "coordinador@ied.co",        "password": "Demo1234!"}
