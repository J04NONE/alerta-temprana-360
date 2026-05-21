from dataclasses import dataclass


TRIAGE_MAP = {
    'MOD-01': 'critico',
    'MOD-02': 'alto',
    'MOD-03': 'critico',
    'MOD-04': 'alto',
    'MOD-05': 'medio',
    'MOD-06': 'medio',
}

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
