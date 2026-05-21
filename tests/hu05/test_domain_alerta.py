"""
Tests de dominio HU-05 — Registro de Alerta en Módulo SED
Tests puros sin base de datos; usan repos en memoria.
"""

import unittest
from datetime import datetime, timezone

from at360.application.use_cases.registrar_alerta import (
    RegistrarAlertaUseCase,
    ModuloInvalidoError,
    ChecklistSEDIncompletoError,
)
from at360.application.dtos.alerta_dto import AlertaDTO
from at360.domain.alerta import Alerta
from at360.domain.usuario import Usuario, NivelAcceso, RolUsuario
from at360.ports.repositories import IAlertaRepository


# ---------------------------------------------------------------------------
# Repo en memoria
# ---------------------------------------------------------------------------

class AlertaRepoEnMemoria(IAlertaRepository):

    def __init__(self):
        self._alertas = []
        self._next_id = 1

    def guardar(self, alerta: Alerta) -> Alerta:
        guardada = Alerta(
            id=self._next_id,
            modulo=alerta.modulo,
            estado=alerta.estado,
            nivel_riesgo=alerta.nivel_riesgo,
            descripcion=alerta.descripcion,
            estudiante_id=alerta.estudiante_id,
            docente_id=alerta.docente_id,
            fecha_incidente=alerta.fecha_incidente,
            estado_nna=alerta.estado_nna,
            testigos_evidencias=alerta.testigos_evidencias,
            registro_acciones=alerta.registro_acciones,
            timestamp=datetime.now(tz=timezone.utc),
        )
        self._alertas.append(guardada)
        self._next_id += 1
        return guardada

    def buscar_por_id(self, alerta_id: int) -> Alerta:
        return next(a for a in self._alertas if a.id == alerta_id)

    def listar_por_estudiante(self, estudiante_id: int) -> list:
        return [a for a in self._alertas if a.estudiante_id == estudiante_id]

    def actualizar_estado(self, alerta_id: int, nuevo_estado: str) -> Alerta:
        self._alertas = [
            Alerta(
                id=a.id, modulo=a.modulo, estado=nuevo_estado,
                nivel_riesgo=a.nivel_riesgo, descripcion=a.descripcion,
                estudiante_id=a.estudiante_id, docente_id=a.docente_id,
                fecha_incidente=a.fecha_incidente, estado_nna=a.estado_nna,
                testigos_evidencias=a.testigos_evidencias,
                registro_acciones=a.registro_acciones,
                timestamp=a.timestamp,
            ) if a.id == alerta_id else a
            for a in self._alertas
        ]
        return next(a for a in self._alertas if a.id == alerta_id)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_DT = datetime(2025, 6, 1, 14, 30, tzinfo=timezone.utc)


def _docente():
    return Usuario(
        id=1,
        correo='docente@ied.co',
        nombre_completo='Docente Test',
        rol=RolUsuario.DOCENTE,
        sede_id=1,
        nivel_acceso=NivelAcceso.DOCENTE,
    )


def _use_case():
    return RegistrarAlertaUseCase(repo=AlertaRepoEnMemoria())


def _dto(modulo='MOD-01', descripcion='Descripción de prueba suficientemente larga.', estudiante_id=42,
         fecha_incidente=None, estado_nna=None):
    return AlertaDTO(
        modulo=modulo, descripcion=descripcion, estudiante_id=estudiante_id,
        fecha_incidente=fecha_incidente, estado_nna=estado_nna,
    )


def _dto_completo(modulo='MOD-01', descripcion='Descripción de prueba suficientemente larga.', estudiante_id=42):
    """Helper con campos checklist completos."""
    return AlertaDTO(
        modulo=modulo, descripcion=descripcion, estudiante_id=estudiante_id,
        fecha_incidente=_DT, estado_nna='estable',
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestTriageAutomatico(unittest.TestCase):

    def test_mod01_abuso_violencia_es_critico(self):
        alerta = _use_case().ejecutar(_dto_completo('MOD-01'), docente=_docente())
        self.assertEqual(alerta.nivel_riesgo, 'critico')

    def test_mod03_conducta_suicida_es_critico(self):
        alerta = _use_case().ejecutar(_dto_completo('MOD-03'), docente=_docente())
        self.assertEqual(alerta.nivel_riesgo, 'critico')

    def test_mod02_accidentalidad_es_alto(self):
        alerta = _use_case().ejecutar(_dto_completo('MOD-02'), docente=_docente())
        self.assertEqual(alerta.nivel_riesgo, 'alto')

    def test_mod04_consumo_spa_es_alto(self):
        alerta = _use_case().ejecutar(_dto_completo('MOD-04'), docente=_docente())
        self.assertEqual(alerta.nivel_riesgo, 'alto')

    def test_mod05_maternidad_es_medio(self):
        alerta = _use_case().ejecutar(_dto_completo('MOD-05'), docente=_docente())
        self.assertEqual(alerta.nivel_riesgo, 'medio')

    def test_mod06_trastornos_aprendizaje_es_medio(self):
        alerta = _use_case().ejecutar(_dto_completo('MOD-06'), docente=_docente())
        self.assertEqual(alerta.nivel_riesgo, 'medio')


class TestEstadoYModulo(unittest.TestCase):

    def test_estado_inicial_es_activa(self):
        """
        Toda alerta recién creada debe tener estado 'activa'.
        """
        alerta = _use_case().ejecutar(_dto_completo('MOD-01'), docente=_docente())
        self.assertEqual(alerta.estado, 'activa')

    def test_modulo_invalido_lanza_error(self):
        """
        Un módulo fuera del catálogo SED debe lanzar ModuloInvalidoError.
        """
        with self.assertRaises(ModuloInvalidoError):
            _use_case().ejecutar(_dto_completo('MOD-99'), docente=_docente())
