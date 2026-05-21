from at360.domain.dato_academico import DatoAcademico
from at360.domain.alerta import TRIAGE_MAP
from at360.ports.repositories import IAlertaRepository, IDatoAcademicoRepository
import csv
import io


COLUMNAS_REQUERIDAS = {
    'estudiante_id', 'nombre', 'asignatura',
    'nota', 'num_matriculas', 'docente_id'
}


class CargarDatosMasivosUseCase:

    def __init__(
        self,
        alerta_repo: IAlertaRepository,
        dato_repo: IDatoAcademicoRepository,
    ):
        self._alerta_repo = alerta_repo
        self._dato_repo   = dato_repo

    def ejecutar(self, archivo_csv: str, actor_id: int) -> dict:
        errores = []
        datos   = []

        reader = csv.DictReader(io.StringIO(archivo_csv))

        if not COLUMNAS_REQUERIDAS.issubset(set(reader.fieldnames or [])):
            faltantes = COLUMNAS_REQUERIDAS - set(reader.fieldnames or [])
            return {
                'exito': False,
                'errores': [f'Columnas faltantes: {", ".join(faltantes)}'],
            }

        for numero_fila, fila in enumerate(reader, start=2):
            error = self._validar_fila(fila, numero_fila)
            if error:
                errores.append(error)
                continue

            datos.append(DatoAcademico(
                estudiante_id  = int(fila['estudiante_id']),
                nombre         = fila['nombre'].strip(),
                asignatura     = fila['asignatura'].strip(),
                nota           = float(fila['nota']),
                num_matriculas = int(fila['num_matriculas']),
                docente_id     = int(fila['docente_id']),
            ))

        if errores:
            return {'exito': False, 'errores': errores}

        total             = self._dato_repo.guardar_lote(datos)
        alertas_generadas = self._activar_motor_riesgo(datos)

        return {
            'exito': True,
            'total_importados': total,
            'alertas_generadas': alertas_generadas,
            'mensaje': (
                f'{total} estudiantes importados. '
                f'Triage automático activado: {alertas_generadas} alertas MOD-06 generadas.'
            ),
        }

    def _validar_fila(self, fila: dict, numero_fila: int) -> str | None:
        try:
            float(fila['nota'])
            int(fila['num_matriculas'])
            int(fila['estudiante_id'])
            int(fila['docente_id'])
        except (ValueError, KeyError) as e:
            return f'Fila {numero_fila}: valor inválido — {e}'

        if not fila.get('nombre', '').strip():
            return f'Fila {numero_fila}: el campo nombre está vacío'

        if not fila.get('asignatura', '').strip():
            return f'Fila {numero_fila}: el campo asignatura está vacío'

        return None

    def _activar_motor_riesgo(self, datos: list[DatoAcademico]) -> int:
        from at360.domain.alerta import Alerta
        from datetime import datetime
        alertas = 0
        for dato in datos:
            if dato.tiene_indicador_riesgo():
                alerta = Alerta(
                    id            = None,
                    modulo        = 'MOD-06',
                    estado        = 'activa',
                    nivel_riesgo  = 'medio',
                    descripcion   = (
                        f'Indicador indirecto detectado — '
                        f'{dato.nombre} | {dato.asignatura} | '
                        f'nota={dato.nota} | matrículas={dato.num_matriculas}'
                    ),
                    estudiante_id = dato.estudiante_id,
                    docente_id    = dato.docente_id,
                    timestamp     = None,
                )
                self._alerta_repo.guardar(alerta)
                alertas += 1
        return alertas
