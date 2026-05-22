import csv
import io

from at360.ports.repositories import IGrupoRepository, IAlertaRepository, IAuditoriaRepository


COLUMNAS_REQUERIDAS = {'tipo_novedad', 'estudiante_id', 'nombre', 'docente_nuevo_id', 'docente_origen_id'}
TIPOS_VALIDOS       = {'traslado', 'retiro', 'nueva_asignacion'}

ACTOR_SISTEMA = 'sistema@at360.interno'


class CargarDeltaCSVUseCase:

    def __init__(
        self,
        grupo_repo:     IGrupoRepository,
        alerta_repo:    IAlertaRepository,
        auditoria_repo: IAuditoriaRepository,
    ):
        self._grupo_repo     = grupo_repo
        self._alerta_repo    = alerta_repo
        self._auditoria_repo = auditoria_repo

    def ejecutar(self, archivo_csv: str, actor_id: int) -> dict:
        errores = []
        filas   = []

        reader = csv.DictReader(io.StringIO(archivo_csv))

        if not COLUMNAS_REQUERIDAS.issubset(set(reader.fieldnames or [])):
            faltantes = COLUMNAS_REQUERIDAS - set(reader.fieldnames or [])
            return {
                'exito':   False,
                'errores': [f'Columnas faltantes: {", ".join(sorted(faltantes))}'],
            }

        for num, fila in enumerate(reader, start=2):
            error = self._validar_fila(fila, num)
            if error:
                errores.append(error)
            else:
                filas.append(fila)

        if errores:
            return {'exito': False, 'errores': errores}

        return self._procesar(filas)

    # ------------------------------------------------------------------
    # Validación estructural (sin BD)
    # ------------------------------------------------------------------

    def _validar_fila(self, fila: dict, num: int) -> str | None:
        tipo = fila.get('tipo_novedad', '').strip()
        if tipo not in TIPOS_VALIDOS:
            return f'Fila {num}: tipo_novedad "{tipo}" inválido. Válidos: {", ".join(sorted(TIPOS_VALIDOS))}'

        try:
            int(fila['estudiante_id'])
        except (ValueError, KeyError):
            return f'Fila {num}: estudiante_id debe ser un entero'

        if not fila.get('nombre', '').strip():
            return f'Fila {num}: nombre está vacío'

        if tipo in ('traslado', 'nueva_asignacion'):
            try:
                int(fila['docente_nuevo_id'])
            except (ValueError, KeyError, TypeError):
                return f'Fila {num}: docente_nuevo_id es requerido para {tipo}'

        if tipo in ('traslado', 'retiro'):
            try:
                int(fila['docente_origen_id'])
            except (ValueError, KeyError, TypeError):
                return f'Fila {num}: docente_origen_id es requerido para {tipo}'

        return None

    # ------------------------------------------------------------------
    # Procesamiento (con BD)
    # ------------------------------------------------------------------

    def _procesar(self, filas: list[dict]) -> dict:
        traslados         = 0
        retiros           = 0
        nuevas            = 0
        bloqueados        = []

        for fila in filas:
            tipo          = fila['tipo_novedad'].strip()
            estudiante_id = int(fila['estudiante_id'])
            nombre        = fila['nombre'].strip()
            nuevo_id      = int(fila['docente_nuevo_id'])  if fila.get('docente_nuevo_id', '').strip()  else None
            origen_id     = int(fila['docente_origen_id']) if fila.get('docente_origen_id', '').strip() else None

            if tipo == 'traslado':
                try:
                    self._grupo_repo.remover_estudiante(origen_id, estudiante_id)
                    self._grupo_repo.crear_asignacion(
                        docente_id        = nuevo_id,
                        estudiante_id     = estudiante_id,
                        nombre_estudiante = nombre,
                        novedad_pendiente = True,
                    )
                    traslados += 1
                except Exception as e:
                    bloqueados.append({'estudiante_id': estudiante_id, 'razon': str(e)})

            elif tipo == 'retiro':
                alertas_activas = [
                    a for a in self._alerta_repo.listar_por_estudiante(estudiante_id)
                    if a.estado in ('activa', 'en_seguimiento')
                ]
                if alertas_activas:
                    bloqueados.append({
                        'estudiante_id': estudiante_id,
                        'razon': (
                            f'Tiene {len(alertas_activas)} alerta(s) activa(s). '
                            'Requiere Hand-off antes de retirar.'
                        ),
                    })
                    self._auditoria_repo.registrar(
                        actor_correo = ACTOR_SISTEMA,
                        evento       = 'RETIRO_BLOQUEADO',
                        detalle      = {
                            'estudiante_id':   estudiante_id,
                            'docente_id':      origen_id,
                            'num_alertas':     len(alertas_activas),
                        },
                    )
                    self._auditoria_repo.registrar(
                        actor_correo = ACTOR_SISTEMA,
                        evento       = 'NOTIFICACION_COORDINADOR_RETIRO_BLOQUEADO',
                        detalle      = {
                            'estudiante_id': estudiante_id,
                            'nombre':        nombre,
                            'docente_id':    origen_id,
                            'num_alertas':   len(alertas_activas),
                            'mensaje': (
                                f'El estudiante {nombre} (id={estudiante_id}) no pudo ser retirado '
                                f'porque tiene {len(alertas_activas)} alerta(s) activa(s) sin resolver.'
                            ),
                        },
                    )
                else:
                    try:
                        self._grupo_repo.remover_estudiante(origen_id, estudiante_id)
                        retiros += 1
                    except Exception as e:
                        bloqueados.append({'estudiante_id': estudiante_id, 'razon': str(e)})

            elif tipo == 'nueva_asignacion':
                try:
                    self._grupo_repo.crear_asignacion(
                        docente_id        = nuevo_id,
                        estudiante_id     = estudiante_id,
                        nombre_estudiante = nombre,
                        novedad_pendiente = True,
                    )
                    nuevas += 1
                except Exception as e:
                    bloqueados.append({'estudiante_id': estudiante_id, 'razon': str(e)})

        procesados = traslados + retiros + nuevas
        return {
            'exito':              True,
            'procesados':         procesados,
            'traslados':          traslados,
            'retiros':            retiros,
            'nuevas_asignaciones': nuevas,
            'bloqueados':         bloqueados,
            'mensaje': (
                f'{procesados} novedades aplicadas. '
                f'{len(bloqueados)} bloqueada(s) por alertas activas o error.'
            ),
        }
