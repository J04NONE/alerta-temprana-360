"""
Tests de dominio HU-09 — Registrar Intervención en Bitácora de Seguimiento
Tests puros sin base de datos; usan repos en memoria.
"""

import unittest
from datetime import datetime, timezone

from at360.application.use_cases.registrar_seguimiento import (
    RegistrarSeguimientoUseCase,
    TipoIntervencionInvalidoError,
    AlertaNoEncontradaError,
)
from at360.application.dtos.seguimiento_dto import SeguimientoDTO
from at360.domain.seguimiento import Seguimiento, TIPOS_INTERVENCION
from at360.domain.alerta import Alerta
from at360.domain.usuario import Usuario, NivelAcceso, RolUsuario
from at360.ports.repositories import ISeguimientoRepository, IAlertaRepository


# ---------------------------------------------------------------------------
# Repos en memoria
# ---------------------------------------------------------------------------

class SeguimientoRepoEnMemoria(ISeguimientoRepository):

    def __init__(self):
        self._seguimientos = []
        self._next_id = 1

    def guardar(self, seguimiento: Seguimiento) -> Seguimiento:
        guardado = Seguimiento(
            id=self._next_id,
            alerta_id=seguimiento.alerta_id,
            actor_id=seguimiento.actor_id,
            tipo_intervencion=seguimiento.tipo_intervencion,
            observaciones=seguimiento.observaciones,
            timestamp=datetime.now(tz=timezone.utc),
        )
        self._seguimientos.append(guardado)
        self._next_id += 1
        return guardado

    def listar_por_alerta(self, alerta_id: int) -> list:
        return [s for s in self._seguimientos if s.alerta_id == alerta_id]


class AlertaRepoEnMemoria(IAlertaRepository):

    def __init__(self, alertas: list[Alerta] | None = None):
        self._alertas = list(alertas or [])
        self._next_id = max((a.id for a in self._alertas if a.id), default=0) + 1

    def guardar(self, alerta: Alerta) -> Alerta:
        guardada = Alerta(
            id=self._next_id,
            modulo=alerta.modulo,
            estado=alerta.estado,
            nivel_riesgo=alerta.nivel_riesgo,
            descripcion=alerta.descripcion,
            estudiante_id=alerta.estudiante_id,
            docente_id=alerta.docente_id,
            timestamp=datetime.now(tz=timezone.utc),
        )
        self._alertas.append(guardada)
        self._next_id += 1
        return guardada

    def buscar_por_id(self, alerta_id: int) -> Alerta:
        try:
            return next(a for a in self._alertas if a.id == alerta_id)
        except StopIteration:
            raise ValueError(f'Alerta {alerta_id} no encontrada.')

    def listar_por_estudiante(self, estudiante_id: int) -> list:
        return [a for a in self._alertas if a.estudiante_id == estudiante_id]

    def actualizar_estado(self, alerta_id: int, nuevo_estado: str) -> Alerta:
        self._alertas = [
            Alerta(
                id=a.id, modulo=a.modulo, estado=nuevo_estado,
                nivel_riesgo=a.nivel_riesgo, descripcion=a.descripcion,
                estudiante_id=a.estudiante_id, docente_id=a.docente_id,
                timestamp=a.timestamp,
            ) if a.id == alerta_id else a
            for a in self._alertas
        ]
        return next(a for a in self._alertas if a.id == alerta_id)

    def listar_activas_por_criticidad(self) -> list:
        return [a for a in self._alertas if a.estado in ('activa', 'en_seguimiento')]

    def actualizar_ultimo_seguimiento(self, alerta_id, timestamp): pass


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _alerta_activa(alerta_id=1):
    return Alerta(
        id=alerta_id,
        modulo='MOD-01',
        estado='activa',
        nivel_riesgo='critico',
        descripcion='Situación de riesgo detectada.',
        estudiante_id=42,
        docente_id=1,
        timestamp=datetime.now(tz=timezone.utc),
    )


def _docente():
    return Usuario(
        id=1,
        correo='docente@ied.co',
        nombre_completo='Docente Test',
        rol=RolUsuario.DOCENTE,
        sede_id=1,
        nivel_acceso=NivelAcceso.DOCENTE,
    )


def _use_case(alerta_id=1):
    alerta_repo = AlertaRepoEnMemoria(alertas=[_alerta_activa(alerta_id)])
    seguimiento_repo = SeguimientoRepoEnMemoria()
    return RegistrarSeguimientoUseCase(
        seguimiento_repo=seguimiento_repo,
        alerta_repo=alerta_repo,
    )


def _dto(tipo='llamada', observaciones='Se contactó al padre exitosamente.', alerta_id=1):
    return SeguimientoDTO(
        alerta_id=alerta_id,
        tipo_intervencion=tipo,
        observaciones=observaciones,
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestTiposIntervencion(unittest.TestCase):

    def test_tipos_validos_incluyen_los_tres_del_spec(self):
        self.assertIn('llamada', TIPOS_INTERVENCION)
        self.assertIn('reunion', TIPOS_INTERVENCION)
        self.assertIn('citacion', TIPOS_INTERVENCION)

    def test_tipo_invalido_lanza_error(self):
        with self.assertRaises(TipoIntervencionInvalidoError):
            _use_case().ejecutar(_dto(tipo='email'), actor=_docente())

    def test_tipo_vacio_lanza_error(self):
        with self.assertRaises(TipoIntervencionInvalidoError):
            _use_case().ejecutar(_dto(tipo=''), actor=_docente())


class TestRegistroInmutable(unittest.TestCase):

    def test_seguimiento_guarda_con_timestamp(self):
        """El timestamp debe venir del servidor (auto), no del cliente."""
        seguimiento = _use_case().ejecutar(_dto(), actor=_docente())
        self.assertIsNotNone(seguimiento.timestamp)

    def test_seguimiento_guarda_con_id(self):
        seguimiento = _use_case().ejecutar(_dto(), actor=_docente())
        self.assertIsNotNone(seguimiento.id)

    def test_seguimiento_preserva_actor_id(self):
        seguimiento = _use_case().ejecutar(_dto(), actor=_docente())
        self.assertEqual(seguimiento.actor_id, _docente().id)


class TestCambioDeEstado(unittest.TestCase):

    def test_alerta_activa_pasa_a_en_seguimiento(self):
        """
        Dado que la alerta está 'activa'
        Cuando se registra un seguimiento
        Entonces el estado cambia a 'en_seguimiento'.
        """
        alerta_repo = AlertaRepoEnMemoria(alertas=[_alerta_activa(alerta_id=1)])
        uc = RegistrarSeguimientoUseCase(
            seguimiento_repo=SeguimientoRepoEnMemoria(),
            alerta_repo=alerta_repo,
        )
        uc.ejecutar(_dto(alerta_id=1), actor=_docente())

        alerta_actualizada = alerta_repo.buscar_por_id(1)
        self.assertEqual(alerta_actualizada.estado, 'en_seguimiento')

    def test_alerta_en_seguimiento_no_cambia_estado(self):
        """
        Si la alerta ya está 'en_seguimiento', no debe cambiar a otro estado.
        """
        alerta_en_seguimiento = Alerta(
            id=2, modulo='MOD-02', estado='en_seguimiento', nivel_riesgo='alto',
            descripcion='Caso en curso.', estudiante_id=10, docente_id=1,
            timestamp=datetime.now(tz=timezone.utc),
        )
        alerta_repo = AlertaRepoEnMemoria(alertas=[alerta_en_seguimiento])
        uc = RegistrarSeguimientoUseCase(
            seguimiento_repo=SeguimientoRepoEnMemoria(),
            alerta_repo=alerta_repo,
        )
        uc.ejecutar(_dto(alerta_id=2), actor=_docente())

        alerta_despues = alerta_repo.buscar_por_id(2)
        self.assertEqual(alerta_despues.estado, 'en_seguimiento')


class TestAlertaNoEncontrada(unittest.TestCase):

    def test_alerta_inexistente_lanza_error(self):
        """
        Dado que la alerta_id no existe en el repositorio
        Cuando se intenta registrar seguimiento
        Entonces se lanza AlertaNoEncontradaError.
        """
        alerta_repo = AlertaRepoEnMemoria(alertas=[])
        uc = RegistrarSeguimientoUseCase(
            seguimiento_repo=SeguimientoRepoEnMemoria(),
            alerta_repo=alerta_repo,
        )
        with self.assertRaises(AlertaNoEncontradaError):
            uc.ejecutar(_dto(alerta_id=999), actor=_docente())
