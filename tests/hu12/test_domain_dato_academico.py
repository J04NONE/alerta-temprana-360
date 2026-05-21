"""
Tests de dominio HU-12 — DatoAcademico
Tests puros sin base de datos.
"""

import unittest

from at360.domain.dato_academico import DatoAcademico


def _dato(nota=3.5, num_matriculas=1):
    return DatoAcademico(
        estudiante_id  = 1,
        nombre         = 'Juan Pérez',
        asignatura     = 'Matemáticas',
        nota           = nota,
        num_matriculas = num_matriculas,
        docente_id     = 10,
    )


class TestIndicadoresRiesgo(unittest.TestCase):

    def test_nota_cero_es_indicador_de_riesgo(self):
        """
        Dado un estudiante con nota 0.0
        Entonces tiene_indicador_riesgo() retorna True.
        """
        self.assertTrue(_dato(nota=0.0).tiene_indicador_riesgo())

    def test_tres_matriculas_es_indicador_de_riesgo(self):
        """
        Dado un estudiante con 3 matrículas en la misma asignatura
        Entonces tiene_indicador_riesgo() retorna True.
        """
        self.assertTrue(_dato(num_matriculas=3).tiene_indicador_riesgo())

    def test_mas_de_tres_matriculas_es_indicador_de_riesgo(self):
        """
        Dado un estudiante con más de 3 matrículas
        Entonces tiene_indicador_riesgo() retorna True.
        """
        self.assertTrue(_dato(num_matriculas=5).tiene_indicador_riesgo())

    def test_nota_normal_sin_riesgo(self):
        """
        Dado un estudiante con nota 3.5 y 1 matrícula
        Entonces tiene_indicador_riesgo() retorna False.
        """
        self.assertFalse(_dato(nota=3.5, num_matriculas=1).tiene_indicador_riesgo())

    def test_dos_matriculas_sin_riesgo(self):
        """
        Dado un estudiante con 2 matrículas
        Entonces tiene_indicador_riesgo() retorna False.
        """
        self.assertFalse(_dato(num_matriculas=2).tiene_indicador_riesgo())
