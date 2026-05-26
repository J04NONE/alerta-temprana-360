"""
Tests de aceptación HU-03 — Confirmación Activa de Vigencia de Grupo
"""

import unittest
from datetime import datetime, timezone, timedelta

from at360.domain.grupo import GrupoAsignacion, DIAS_VIGENCIA
from at360.domain.alerta import Alerta
from at360.domain.usuario import Usuario, NivelAcceso, RolUsuario
from at360.ports.repositories import IGrupoRepository, IAlertaRepository
from at360.application.use_cases.confirmar_grupo import (
    ListarGrupoUseCase,
    ConfirmarGrupoUseCase,
    RemoverEstudianteUseCase,
    PermisoDenegadoError,
    EstudianteConAlertaActivaError,
)


# ---------------------------------------------------------------------------
# Repos en memoria
# ---------------------------------------------------------------------------

class GrupoRepoEnMemoria(IGrupoRepository):

    def __init__(self, asignaciones: list[GrupoAsignacion] | None = None):
        self._data = list(asignaciones or [])
        self._next_id = max((a.id for a in self._data if a.id), default=0) + 1

    def listar_por_docente(self, docente_id: int) -> list[GrupoAsignacion]:
        return [a for a in self._data if a.docente_id == docente_id and a.activo]

    def confirmar_grupo(self, docente_id: int) -> list[GrupoAsignacion]:
        ahora = datetime.now(tz=timezone.utc)
        nuevas = []
        for a in self._data:
            if a.docente_id == docente_id and a.activo:
                actualizada = GrupoAsignacion(
                    id=a.id, docente_id=a.docente_id, estudiante_id=a.estudiante_id,
                    nombre_estudiante=a.nombre_estudiante,
                    confirmado_en=ahora,
                    vigente_hasta=ahora + timedelta(days=DIAS_VIGENCIA),
                    activo=True,
                )
                nuevas.append(actualizada)
            else:
                nuevas.append(a)
        self._data = nuevas
        return self.listar_por_docente(docente_id)

    def remover_estudiante(self, docente_id: int, estudiante_id: int) -> GrupoAsignacion:
        for i, a in enumerate(self._data):
            if a.docente_id == docente_id and a.estudiante_id == estudiante_id and a.activo:
                removida = GrupoAsignacion(
                    id=a.id, docente_id=a.docente_id, estudiante_id=a.estudiante_id,
                    nombre_estudiante=a.nombre_estudiante,
                    confirmado_en=a.confirmado_en, vigente_hasta=a.vigente_hasta,
                    activo=False,
                )
                self._data[i] = removida
                return removida
        raise ValueError(f'Estudiante {estudiante_id} no encontrado en grupo de docente {docente_id}')

    def tiene_confirmacion_vigente(self, docente_id: int) -> bool:
        ahora = datetime.now(tz=timezone.utc)
        return any(
            a.vigente_hasta and a.vigente_hasta > ahora
            for a in self._data
            if a.docente_id == docente_id and a.activo
        )

    def crear_asignacion(self, docente_id: int, estudiante_id: int, nombre_estudiante: str) -> GrupoAsignacion:
        nueva = GrupoAsignacion(
            id=self._next_id, docente_id=docente_id, estudiante_id=estudiante_id,
            nombre_estudiante=nombre_estudiante,
            confirmado_en=None, vigente_hasta=None, activo=True,
        )
        self._next_id += 1
        self._data.append(nueva)
        return nueva


class AlertaRepoEnMemoria(IAlertaRepository):

    def __init__(self, alertas: list[Alerta] | None = None):
        self._alertas = list(alertas or [])

    def guardar(self, alerta: Alerta) -> Alerta: return alerta
    def buscar_por_id(self, alerta_id: int) -> Alerta: raise NotImplementedError
    def actualizar_estado(self, alerta_id: int, nuevo_estado: str) -> Alerta: raise NotImplementedError
    def listar_activas_por_criticidad(self) -> list: return []
    def actualizar_ultimo_seguimiento(self, alerta_id, timestamp): pass

    def listar_por_estudiante(self, estudiante_id: int) -> list[Alerta]:
        return [a for a in self._alertas if a.estudiante_id == estudiante_id]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _docente(id=1):
    return Usuario(id=id, correo='docente@ied.co', nombre_completo='Docente Test',
                   rol=RolUsuario.DOCENTE, sede_id=1, nivel_acceso=NivelAcceso.DOCENTE)


def _coordinador():
    return Usuario(id=2, correo='coord@ied.co', nombre_completo='Coordinador',
                   rol=RolUsuario.COORDINADOR, sede_id=1, nivel_acceso=NivelAcceso.COORDINADOR)


def _asignacion(docente_id=1, estudiante_id=10, confirmado_en=None, dias_atras=None):
    if dias_atras is not None:
        confirmado_en = datetime.now(tz=timezone.utc) - timedelta(days=dias_atras)
        vigente_hasta = confirmado_en + timedelta(days=DIAS_VIGENCIA)
    else:
        vigente_hasta = None
    return GrupoAsignacion(
        id=estudiante_id, docente_id=docente_id, estudiante_id=estudiante_id,
        nombre_estudiante=f'Estudiante {estudiante_id}',
        confirmado_en=confirmado_en, vigente_hasta=vigente_hasta, activo=True,
    )


def _alerta_activa(estudiante_id=10):
    return Alerta(id=1, modulo='MOD-01', estado='activa', nivel_riesgo='critico',
                  descripcion='test', estudiante_id=estudiante_id, docente_id=1)


# ---------------------------------------------------------------------------
# Tests de dominio — GrupoAsignacion.semaforo()
# ---------------------------------------------------------------------------

class TestSemaforoDominio(unittest.TestCase):

    def test_sin_confirmacion_semaforo_es_rojo(self):
        a = _asignacion(confirmado_en=None)
        self.assertEqual(a.semaforo(), 'rojo')

    def test_confirmacion_reciente_semaforo_es_verde(self):
        a = _asignacion(dias_atras=1)
        self.assertEqual(a.semaforo(), 'verde')

    def test_confirmacion_de_hace_exactamente_15_dias_es_rojo(self):
        confirmado_en = datetime.now(tz=timezone.utc) - timedelta(days=15, seconds=1)
        a = GrupoAsignacion(
            id=1, docente_id=1, estudiante_id=10, nombre_estudiante='Test',
            confirmado_en=confirmado_en,
            vigente_hasta=confirmado_en + timedelta(days=DIAS_VIGENCIA),
            activo=True,
        )
        self.assertEqual(a.semaforo(), 'rojo')

    def test_confirmacion_de_hace_14_dias_es_verde(self):
        a = _asignacion(dias_atras=14)
        self.assertEqual(a.semaforo(), 'verde')

    def test_confirmacion_vencida_retorna_true(self):
        a = _asignacion(dias_atras=20)
        self.assertTrue(a.confirmacion_vencida())

    def test_confirmacion_vigente_retorna_false(self):
        a = _asignacion(dias_atras=5)
        self.assertFalse(a.confirmacion_vencida())


# ---------------------------------------------------------------------------
# Tests de use cases
# ---------------------------------------------------------------------------

class TestListarGrupo(unittest.TestCase):

    def test_docente_lista_sus_estudiantes_activos(self):
        repo = GrupoRepoEnMemoria([_asignacion(1, 10), _asignacion(1, 11)])
        resultado = ListarGrupoUseCase(repo).ejecutar(_docente())
        self.assertEqual(len(resultado), 2)

    def test_coordinador_no_puede_listar_grupo(self):
        with self.assertRaises(PermisoDenegadoError):
            ListarGrupoUseCase(GrupoRepoEnMemoria()).ejecutar(_coordinador())

    def test_lista_vacia_cuando_docente_no_tiene_estudiantes(self):
        repo = GrupoRepoEnMemoria([])
        resultado = ListarGrupoUseCase(repo).ejecutar(_docente())
        self.assertEqual(resultado, [])


class TestConfirmarGrupo(unittest.TestCase):

    def test_confirmar_actualiza_confirmado_en(self):
        repo = GrupoRepoEnMemoria([_asignacion(1, 10)])
        resultado = ConfirmarGrupoUseCase(repo).ejecutar(_docente())
        self.assertIsNotNone(resultado[0].confirmado_en)
        self.assertEqual(resultado[0].semaforo(), 'verde')

    def test_confirmar_actualiza_vigente_hasta_15_dias(self):
        repo = GrupoRepoEnMemoria([_asignacion(1, 10)])
        resultado = ConfirmarGrupoUseCase(repo).ejecutar(_docente())
        delta = resultado[0].vigente_hasta - resultado[0].confirmado_en
        self.assertEqual(delta.days, DIAS_VIGENCIA)

    def test_confirmar_cambia_semaforo_de_rojo_a_verde(self):
        asignacion_vencida = _asignacion(dias_atras=20)
        repo = GrupoRepoEnMemoria([asignacion_vencida])
        self.assertEqual(asignacion_vencida.semaforo(), 'rojo')
        resultado = ConfirmarGrupoUseCase(repo).ejecutar(_docente())
        self.assertEqual(resultado[0].semaforo(), 'verde')

    def test_coordinador_no_puede_confirmar_grupo(self):
        with self.assertRaises(PermisoDenegadoError):
            ConfirmarGrupoUseCase(GrupoRepoEnMemoria()).ejecutar(_coordinador())


class TestRemoverEstudiante(unittest.TestCase):

    def test_remover_estudiante_sin_alertas_activas(self):
        repo_grupo = GrupoRepoEnMemoria([_asignacion(1, 10)])
        repo_alerta = AlertaRepoEnMemoria([])
        resultado = RemoverEstudianteUseCase(repo_grupo, repo_alerta).ejecutar(_docente(), 10)
        self.assertFalse(resultado.activo)

    def test_remover_estudiante_con_alerta_activa_lanza_error(self):
        repo_grupo = GrupoRepoEnMemoria([_asignacion(1, 10)])
        repo_alerta = AlertaRepoEnMemoria([_alerta_activa(10)])
        with self.assertRaises(EstudianteConAlertaActivaError):
            RemoverEstudianteUseCase(repo_grupo, repo_alerta).ejecutar(_docente(), 10)

    def test_coordinador_no_puede_remover_estudiante(self):
        with self.assertRaises(PermisoDenegadoError):
            RemoverEstudianteUseCase(
                GrupoRepoEnMemoria(), AlertaRepoEnMemoria()
            ).ejecutar(_coordinador(), 10)

    def test_remover_estudiante_con_alerta_en_seguimiento_lanza_error(self):
        alerta = Alerta(id=1, modulo='MOD-02', estado='en_seguimiento', nivel_riesgo='alto',
                        descripcion='test', estudiante_id=10, docente_id=1)
        repo_grupo = GrupoRepoEnMemoria([_asignacion(1, 10)])
        repo_alerta = AlertaRepoEnMemoria([alerta])
        with self.assertRaises(EstudianteConAlertaActivaError):
            RemoverEstudianteUseCase(repo_grupo, repo_alerta).ejecutar(_docente(), 10)
