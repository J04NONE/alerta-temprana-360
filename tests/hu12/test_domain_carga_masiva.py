"""
Tests de dominio HU-12 — Carga Masiva de Datos Académicos
Tests puros sin base de datos; usan repos en memoria.
"""

import unittest
from datetime import datetime, timezone

from at360.domain.dato_academico import DatoAcademico
from at360.domain.alerta import Alerta
from at360.application.use_cases.cargar_datos_masivos import CargarDatosMasivosUseCase
from at360.domain.grupo import GrupoAsignacion
from at360.ports.repositories import IAlertaRepository, IDatoAcademicoRepository, IGrupoRepository


# ---------------------------------------------------------------------------
# Repos en memoria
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
        return self.buscar_por_id(alerta_id)

    def listar_activas_por_criticidad(self) -> list:
        return [a for a in self._alertas if a.estado in ('activa', 'en_seguimiento')]

    def actualizar_ultimo_seguimiento(self, alerta_id, timestamp): pass


class DatoAcademicoRepoEnMemoria(IDatoAcademicoRepository):

    def __init__(self):
        self._datos = []

    def guardar_lote(self, datos: list[DatoAcademico]) -> int:
        self._datos.extend(datos)
        return len(datos)


class GrupoRepoEnMemoria(IGrupoRepository):

    def __init__(self):
        self._asignaciones = []
        self._next_id = 1

    def listar_por_docente(self, docente_id: int) -> list[GrupoAsignacion]:
        return [a for a in self._asignaciones if a.docente_id == docente_id]

    def confirmar_grupo(self, docente_id: int) -> list[GrupoAsignacion]:
        return self.listar_por_docente(docente_id)

    def remover_estudiante(self, docente_id: int, estudiante_id: int) -> GrupoAsignacion:
        asignacion = next(
            a for a in self._asignaciones
            if a.docente_id == docente_id and a.estudiante_id == estudiante_id
        )
        self._asignaciones = [
            a for a in self._asignaciones
            if not (a.docente_id == docente_id and a.estudiante_id == estudiante_id)
        ]
        return asignacion

    def tiene_confirmacion_vigente(self, docente_id: int) -> bool:
        return any(a.activo and not a.confirmacion_vencida() for a in self._asignaciones if a.docente_id == docente_id)

    def crear_asignacion(
        self,
        docente_id: int,
        estudiante_id: int,
        nombre_estudiante: str,
        novedad_pendiente: bool = False,
    ) -> GrupoAsignacion:
        asignacion = GrupoAsignacion(
            id=self._next_id,
            docente_id=docente_id,
            estudiante_id=estudiante_id,
            nombre_estudiante=nombre_estudiante,
            confirmado_en=None,
            vigente_hasta=None,
            activo=True,
            novedad_pendiente=novedad_pendiente,
        )
        self._asignaciones.append(asignacion)
        self._next_id += 1
        return asignacion


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

CSV_VALIDO = """estudiante_id,nombre,asignatura,nota,num_matriculas,docente_id
1,Juan Pérez,Matemáticas,3.5,1,10
2,Ana Gómez,Español,0.0,1,10
3,Luis Torres,Ciencias,4.0,3,10
"""

CSV_SIN_RIESGO = """estudiante_id,nombre,asignatura,nota,num_matriculas,docente_id
1,Juan Pérez,Matemáticas,3.5,1,10
2,Ana Gómez,Español,3.0,2,10
"""

CSV_CON_ERRORES = """estudiante_id,nombre,asignatura,nota,num_matriculas,docente_id
1,Juan Pérez,Matemáticas,no_es_numero,1,10
2,,Español,3.0,1,10
"""

CSV_COLUMNAS_FALTANTES = """estudiante_id,nombre,nota
1,Juan Pérez,3.5
"""


def _use_case():
    return CargarDatosMasivosUseCase(
        alerta_repo=AlertaRepoEnMemoria(),
        dato_repo=DatoAcademicoRepoEnMemoria(),
        grupo_repo=GrupoRepoEnMemoria(),
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestIndicadoresRiesgo(unittest.TestCase):

    def test_nota_cero_genera_alerta_mod06(self):
        """
        Dado un CSV con un estudiante con nota 0.0
        Cuando se ejecuta la carga
        Entonces se genera una alerta MOD-06.
        """
        alerta_repo = AlertaRepoEnMemoria()
        uc = CargarDatosMasivosUseCase(
            alerta_repo=alerta_repo,
            dato_repo=DatoAcademicoRepoEnMemoria(),
            grupo_repo=GrupoRepoEnMemoria(),
        )
        resultado = uc.ejecutar(CSV_VALIDO, actor_id=1)
        self.assertTrue(resultado['exito'])
        self.assertGreater(resultado['alertas_generadas'], 0)

    def test_tres_matriculas_genera_alerta_mod06(self):
        """
        Dado un CSV con un estudiante con 3 matrículas en la misma asignatura
        Cuando se ejecuta la carga
        Entonces se genera una alerta MOD-06.
        """
        alerta_repo = AlertaRepoEnMemoria()
        uc = CargarDatosMasivosUseCase(
            alerta_repo=alerta_repo,
            dato_repo=DatoAcademicoRepoEnMemoria(),
            grupo_repo=GrupoRepoEnMemoria(),
        )
        resultado = uc.ejecutar(CSV_VALIDO, actor_id=1)
        self.assertTrue(resultado['exito'])
        self.assertGreaterEqual(resultado['alertas_generadas'], 1)

    def test_csv_sin_riesgo_no_genera_alertas(self):
        """
        Dado un CSV sin indicadores de riesgo
        Cuando se ejecuta la carga
        Entonces no se genera ninguna alerta MOD-06.
        """
        resultado = _use_case().ejecutar(CSV_SIN_RIESGO, actor_id=1)
        self.assertTrue(resultado['exito'])
        self.assertEqual(resultado['alertas_generadas'], 0)


class TestTransaccionAtomica(unittest.TestCase):

    def test_csv_con_errores_no_importa_nada(self):
        """
        Dado un CSV con filas inválidas
        Cuando se ejecuta la carga
        Entonces ningún registro es importado.
        """
        resultado = _use_case().ejecutar(CSV_CON_ERRORES, actor_id=1)
        self.assertFalse(resultado['exito'])
        self.assertIn('errores', resultado)
        self.assertGreater(len(resultado['errores']), 0)

    def test_csv_columnas_faltantes_rechazado(self):
        """
        Dado un CSV sin las columnas requeridas
        Cuando se ejecuta la carga
        Entonces el sistema lo rechaza con mensaje de columnas faltantes.
        """
        resultado = _use_case().ejecutar(CSV_COLUMNAS_FALTANTES, actor_id=1)
        self.assertFalse(resultado['exito'])
        self.assertTrue(any('faltantes' in e for e in resultado['errores']))

    def test_csv_valido_importa_todos_los_registros(self):
        """
        Dado un CSV válido con 3 filas
        Cuando se ejecuta la carga
        Entonces se importan los 3 registros.
        """
        resultado = _use_case().ejecutar(CSV_VALIDO, actor_id=1)
        self.assertTrue(resultado['exito'])
        self.assertEqual(resultado['total_importados'], 3)
