from dataclasses import dataclass


INDICADORES_RIESGO = {
    'matriculas_repetidas': 3,
    'nota_cero': 0.0,
}


@dataclass(frozen=True)
class DatoAcademico:
    estudiante_id:  int
    nombre:         str
    asignatura:     str
    nota:           float
    num_matriculas: int
    docente_id:     int

    def tiene_indicador_riesgo(self) -> bool:
        if self.num_matriculas >= INDICADORES_RIESGO['matriculas_repetidas']:
            return True
        if self.nota == INDICADORES_RIESGO['nota_cero']:
            return True
        return False
