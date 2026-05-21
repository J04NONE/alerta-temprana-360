"""
Tests de dominio HU-10 — EscalarAlertasUseCase.
No tocan base de datos; verifican la lógica pura de umbrales.
"""

from datetime import datetime, timedelta, timezone
from django.test import SimpleTestCase

from at360.application.dtos.escalacion_dto import AlertaEscalacionDTO
from at360.application.use_cases.escalar_alertas import EscalarAlertasUseCase, UMBRALES_HORAS


AHORA = datetime(2026, 5, 21, 12, 0, 0, tzinfo=timezone.utc)


def _dto(nivel_riesgo: str, horas_atras: float) -> AlertaEscalacionDTO:
    return AlertaEscalacionDTO(
        alerta_id=1,
        nivel_riesgo=nivel_riesgo,
        docente_id=10,
        estudiante_id=77,
        referencia_timestamp=AHORA - timedelta(hours=horas_atras),
    )


class TestEscalarAlertasUseCase(SimpleTestCase):

    def setUp(self):
        self.uc = EscalarAlertasUseCase()

    # ── Crítico (umbral 24 h) ─────────────────────────────────────────────

    def test_critico_sin_seguimiento_supera_24h_escala(self):
        """
        Dado una alerta crítica sin seguimiento por más de 24 h
        Cuando el use case evalúa
        Entonces la incluye en el resultado.
        """
        candidato = _dto('critico', horas_atras=25)
        resultado = self.uc.ejecutar([candidato], AHORA)
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0].alerta_id, 1)

    def test_critico_exactamente_24h_escala(self):
        candidato = _dto('critico', horas_atras=24)
        resultado = self.uc.ejecutar([candidato], AHORA)
        self.assertEqual(len(resultado), 1)

    def test_critico_menos_24h_no_escala(self):
        candidato = _dto('critico', horas_atras=23)
        resultado = self.uc.ejecutar([candidato], AHORA)
        self.assertEqual(len(resultado), 0)

    # ── Alto (umbral 48 h) ────────────────────────────────────────────────

    def test_alto_supera_48h_escala(self):
        candidato = _dto('alto', horas_atras=49)
        resultado = self.uc.ejecutar([candidato], AHORA)
        self.assertEqual(len(resultado), 1)

    def test_alto_menos_48h_no_escala(self):
        candidato = _dto('alto', horas_atras=47)
        resultado = self.uc.ejecutar([candidato], AHORA)
        self.assertEqual(len(resultado), 0)

    # ── Medio (umbral 72 h) ───────────────────────────────────────────────

    def test_medio_supera_72h_escala(self):
        candidato = _dto('medio', horas_atras=73)
        resultado = self.uc.ejecutar([candidato], AHORA)
        self.assertEqual(len(resultado), 1)

    def test_medio_menos_72h_no_escala(self):
        candidato = _dto('medio', horas_atras=71)
        resultado = self.uc.ejecutar([candidato], AHORA)
        self.assertEqual(len(resultado), 0)

    # ── Escenario Gherkin: seguimiento reinicia el contador ───────────────

    def test_seguimiento_reciente_reinicia_contador(self):
        """
        Dado que el Docente registró seguimiento hace 10 h en una alerta de 50 h
        El contador parte del seguimiento (10 h) — no supera umbral crítico (24 h).
        """
        # referencia_timestamp ya es el último seguimiento: hace 10 h
        candidato = _dto('critico', horas_atras=10)
        resultado = self.uc.ejecutar([candidato], AHORA)
        self.assertEqual(len(resultado), 0)

    # ── Lista mixta ───────────────────────────────────────────────────────

    def test_lista_mixta_solo_escala_los_que_superan_umbral(self):
        candidatos = [
            _dto('critico', horas_atras=25),   # escala
            _dto('critico', horas_atras=10),   # no escala
            _dto('alto',    horas_atras=50),   # escala
            _dto('medio',   horas_atras=60),   # no escala
        ]
        resultado = self.uc.ejecutar(candidatos, AHORA)
        self.assertEqual(len(resultado), 2)

    def test_lista_vacia_retorna_vacia(self):
        self.assertEqual(self.uc.ejecutar([], AHORA), [])

    # ── Integridad de constantes ──────────────────────────────────────────

    def test_umbrales_definidos_para_todos_los_niveles(self):
        for nivel in ('critico', 'alto', 'medio'):
            self.assertIn(nivel, UMBRALES_HORAS)
