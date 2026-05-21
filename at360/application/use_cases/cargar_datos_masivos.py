import csv
import io
from django.db import transaction
from at360.domain.dato_academico import DatoAcademico
from at360.adapters.db.datos.dato_academico_db import DatoAcademicoRepositorioDB
from at360.adapters.db.alertas.models import AlertaORM


COLUMNAS_REQUERIDAS = {
    'estudiante_id', 'nombre', 'asignatura',
    'nota', 'num_matriculas', 'docente_id'
}


class CargarDatosMasivos:

    def __init__(self):
        self.repo = DatoAcademicoRepositorioDB()

    def ejecutar(self, archivo_csv: str) -> dict:
        errores = []
        datos   = []

        reader = csv.DictReader(io.StringIO(archivo_csv))

        # Validar que el CSV tenga todas las columnas requeridas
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

        # Transacción atómica: si hay errores no se importa nada
        if errores:
            return {'exito': False, 'errores': errores}

        with transaction.atomic():
            total = self.repo.guardar_lote(datos)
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
        alertas = 0
        for dato in datos:
            if dato.tiene_indicador_riesgo():
                AlertaORM.objects.create(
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
                )
                alertas += 1
        return alertas
