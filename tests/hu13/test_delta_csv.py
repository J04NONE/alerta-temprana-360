"""
Tests de aceptación HU-13 — Carga Incremental Delta-CSV
"""

import unittest

from at360.domain.grupo import GrupoAsignacion
from at360.domain.alerta import Alerta
from at360.ports.repositories import IGrupoRepository, IAlertaRepository, IAuditoriaRepository
from at360.application.use_cases.cargar_delta_csv import CargarDeltaCSVUseCase


# ---------------------------------------------------------------------------
# Repos en memoria
# ---------------------------------------------------------------------------

class GrupoRepoEnMemoria(IGrupoRepository):

    def __init__(self, asignaciones=None):
        self._data = list(asignaciones or [])

    def listar_por_docente(self, docente_id):
        return [a for a in self._data if a.docente_id == docente_id and a.activo]

    def confirmar_grupo(self, docente_id):
        return self.listar_por_docente(docente_id)

    def remover_estudiante(self, docente_id, estudiante_id):
        for i, a in enumerate(self._data):
            if a.docente_id == docente_id and a.estudiante_id == estudiante_id and a.activo:
                removida = GrupoAsignacion(
                    id=a.id, docente_id=a.docente_id, estudiante_id=a.estudiante_id,
                    nombre_estudiante=a.nombre_estudiante,
                    confirmado_en=a.confirmado_en, vigente_hasta=a.vigente_hasta,
                    activo=False, novedad_pendiente=False,
                )
                self._data[i] = removida
                return removida
        raise ValueError(f'Estudiante {estudiante_id} no en grupo de docente {docente_id}')

    def crear_asignacion(self, docente_id, estudiante_id, nombre_estudiante, novedad_pendiente=False):
        nueva = GrupoAsignacion(
            id=None, docente_id=docente_id, estudiante_id=estudiante_id,
            nombre_estudiante=nombre_estudiante,
            confirmado_en=None, vigente_hasta=None, activo=True,
            novedad_pendiente=novedad_pendiente,
        )
        self._data.append(nueva)
        return nueva

    def tiene_confirmacion_vigente(self, docente_id):
        return False


class AlertaRepoEnMemoria(IAlertaRepository):

    def __init__(self, alertas=None):
        self._alertas = list(alertas or [])

    def guardar(self, alerta): return alerta
    def buscar_por_id(self, aid): raise NotImplementedError
    def actualizar_estado(self, aid, estado): raise NotImplementedError
    def listar_activas_por_criticidad(self): return []
    def actualizar_ultimo_seguimiento(self, alerta_id, timestamp): pass

    def listar_por_estudiante(self, estudiante_id):
        return [a for a in self._alertas if a.estudiante_id == estudiante_id]


class AuditoriaRepoEnMemoria(IAuditoriaRepository):

    def __init__(self):
        self.logs = []

    def registrar(self, actor_correo, evento, detalle):
        self.logs.append({'actor': actor_correo, 'evento': evento, 'detalle': detalle})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _asignacion(docente_id, estudiante_id):
    return GrupoAsignacion(
        id=estudiante_id, docente_id=docente_id, estudiante_id=estudiante_id,
        nombre_estudiante=f'Estudiante {estudiante_id}',
        confirmado_en=None, vigente_hasta=None, activo=True,
    )


def _alerta_activa(estudiante_id):
    return Alerta(
        id=1, modulo='MOD-01', estado='activa', nivel_riesgo='critico',
        descripcion='test', estudiante_id=estudiante_id, docente_id=3,
    )


def _csv(*filas):
    cabecera = 'tipo_novedad,estudiante_id,nombre,docente_nuevo_id,docente_origen_id'
    return cabecera + '\n' + '\n'.join(filas)


def _uc(grupo_repo, alerta_repo=None, auditoria_repo=None):
    return CargarDeltaCSVUseCase(
        grupo_repo     = grupo_repo,
        alerta_repo    = alerta_repo or AlertaRepoEnMemoria(),
        auditoria_repo = auditoria_repo or AuditoriaRepoEnMemoria(),
    )


# ---------------------------------------------------------------------------
# Tests de dominio — semáforo amarillo
# ---------------------------------------------------------------------------

class TestSemaforoAmarillo(unittest.TestCase):

    def test_novedad_pendiente_semaforo_es_amarillo(self):
        a = GrupoAsignacion(
            id=1, docente_id=1, estudiante_id=10, nombre_estudiante='Test',
            confirmado_en=None, vigente_hasta=None, activo=True,
            novedad_pendiente=True,
        )
        self.assertEqual(a.semaforo(), 'amarillo')

    def test_sin_novedad_semaforo_es_rojo_si_vencido(self):
        a = GrupoAsignacion(
            id=1, docente_id=1, estudiante_id=10, nombre_estudiante='Test',
            confirmado_en=None, vigente_hasta=None, activo=True,
            novedad_pendiente=False,
        )
        self.assertEqual(a.semaforo(), 'rojo')

    def test_semaforo_existente_verde_no_afectado(self):
        from datetime import datetime, timezone, timedelta
        from at360.domain.grupo import DIAS_VIGENCIA
        ahora = datetime.now(tz=timezone.utc)
        a = GrupoAsignacion(
            id=1, docente_id=1, estudiante_id=10, nombre_estudiante='Test',
            confirmado_en=ahora, vigente_hasta=ahora + timedelta(days=DIAS_VIGENCIA),
            activo=True, novedad_pendiente=False,
        )
        self.assertEqual(a.semaforo(), 'verde')


# ---------------------------------------------------------------------------
# Tests — Validación del CSV
# ---------------------------------------------------------------------------

class TestValidacionDeltaCSV(unittest.TestCase):

    def _uc(self):
        return _uc(GrupoRepoEnMemoria())

    def test_csv_columnas_faltantes_rechazado(self):
        csv_malo = 'tipo_novedad,estudiante_id\ntraslado,101'
        resultado = self._uc().ejecutar(csv_malo, actor_id=1)
        self.assertFalse(resultado['exito'])
        self.assertTrue(any('Columnas faltantes' in e for e in resultado['errores']))

    def test_tipo_novedad_invalido_rechazado(self):
        csv_malo = _csv('baja_definitiva,101,Juan,,3')
        resultado = self._uc().ejecutar(csv_malo, actor_id=1)
        self.assertFalse(resultado['exito'])
        self.assertTrue(any('tipo_novedad' in e for e in resultado['errores']))

    def test_estudiante_id_no_entero_rechazado(self):
        csv_malo = _csv('traslado,ABC,Juan,5,3')
        resultado = self._uc().ejecutar(csv_malo, actor_id=1)
        self.assertFalse(resultado['exito'])

    def test_nombre_vacio_rechazado(self):
        csv_malo = _csv('traslado,101,,5,3')
        resultado = self._uc().ejecutar(csv_malo, actor_id=1)
        self.assertFalse(resultado['exito'])

    def test_traslado_sin_docente_nuevo_rechazado(self):
        csv_malo = _csv('traslado,101,Juan,,3')
        resultado = self._uc().ejecutar(csv_malo, actor_id=1)
        self.assertFalse(resultado['exito'])

    def test_retiro_sin_docente_origen_rechazado(self):
        csv_malo = _csv('retiro,101,Juan,,')
        resultado = self._uc().ejecutar(csv_malo, actor_id=1)
        self.assertFalse(resultado['exito'])


# ---------------------------------------------------------------------------
# Tests — Traslado
# ---------------------------------------------------------------------------

class TestDeltaTraslado(unittest.TestCase):

    def setUp(self):
        self.grupo_repo = GrupoRepoEnMemoria([_asignacion(docente_id=3, estudiante_id=101)])
        self.resultado  = _uc(self.grupo_repo).ejecutar(
            _csv('traslado,101,Juan Perez,5,3'), actor_id=1
        )

    def test_traslado_exitoso(self):
        self.assertTrue(self.resultado['exito'])
        self.assertEqual(self.resultado['traslados'], 1)

    def test_traslado_elimina_del_origen(self):
        activos_origen = self.grupo_repo.listar_por_docente(3)
        self.assertEqual(activos_origen, [])

    def test_traslado_crea_en_receptor_con_novedad(self):
        activos_receptor = self.grupo_repo.listar_por_docente(5)
        self.assertEqual(len(activos_receptor), 1)
        self.assertTrue(activos_receptor[0].novedad_pendiente)

    def test_traslado_semaforo_receptor_es_amarillo(self):
        activos_receptor = self.grupo_repo.listar_por_docente(5)
        self.assertEqual(activos_receptor[0].semaforo(), 'amarillo')


# ---------------------------------------------------------------------------
# Tests — Retiro
# ---------------------------------------------------------------------------

class TestDeltaRetiro(unittest.TestCase):

    def test_retiro_sin_alertas_desactiva_grupo(self):
        grupo_repo = GrupoRepoEnMemoria([_asignacion(docente_id=3, estudiante_id=102)])
        resultado = _uc(grupo_repo).ejecutar(_csv('retiro,102,Maria Garcia,,3'), actor_id=1)
        self.assertTrue(resultado['exito'])
        self.assertEqual(resultado['retiros'], 1)
        self.assertEqual(grupo_repo.listar_por_docente(3), [])

    def test_retiro_con_alerta_activa_queda_bloqueado(self):
        grupo_repo    = GrupoRepoEnMemoria([_asignacion(docente_id=3, estudiante_id=102)])
        alerta_repo   = AlertaRepoEnMemoria([_alerta_activa(102)])
        auditoria_repo = AuditoriaRepoEnMemoria()
        resultado = _uc(grupo_repo, alerta_repo, auditoria_repo).ejecutar(
            _csv('retiro,102,Maria Garcia,,3'), actor_id=1
        )
        self.assertTrue(resultado['exito'])
        self.assertEqual(resultado['retiros'], 0)
        self.assertEqual(len(resultado['bloqueados']), 1)
        self.assertIn('Hand-off', resultado['bloqueados'][0]['razon'])

    def test_retiro_bloqueado_registra_auditoria(self):
        grupo_repo     = GrupoRepoEnMemoria([_asignacion(docente_id=3, estudiante_id=102)])
        alerta_repo    = AlertaRepoEnMemoria([_alerta_activa(102)])
        auditoria_repo = AuditoriaRepoEnMemoria()
        _uc(grupo_repo, alerta_repo, auditoria_repo).ejecutar(
            _csv('retiro,102,Maria Garcia,,3'), actor_id=1
        )
        self.assertEqual(len(auditoria_repo.logs), 2)
        self.assertEqual(auditoria_repo.logs[0]['evento'], 'RETIRO_BLOQUEADO')
        self.assertEqual(auditoria_repo.logs[1]['evento'], 'NOTIFICACION_COORDINADOR_RETIRO_BLOQUEADO')

    def test_retiro_bloqueado_no_modifica_grupo(self):
        grupo_repo  = GrupoRepoEnMemoria([_asignacion(docente_id=3, estudiante_id=102)])
        alerta_repo = AlertaRepoEnMemoria([_alerta_activa(102)])
        _uc(grupo_repo, alerta_repo).ejecutar(_csv('retiro,102,Maria Garcia,,3'), actor_id=1)
        # Estudiante sigue activo en el grupo
        self.assertEqual(len(grupo_repo.listar_por_docente(3)), 1)


# ---------------------------------------------------------------------------
# Tests — Nueva asignación
# ---------------------------------------------------------------------------

class TestDeltaNuevaAsignacion(unittest.TestCase):

    def test_nueva_asignacion_crea_grupo_con_novedad_amarillo(self):
        grupo_repo = GrupoRepoEnMemoria()
        resultado  = _uc(grupo_repo).ejecutar(
            _csv('nueva_asignacion,103,Carlos Lopez,7,'), actor_id=1
        )
        self.assertTrue(resultado['exito'])
        self.assertEqual(resultado['nuevas_asignaciones'], 1)
        activos = grupo_repo.listar_por_docente(7)
        self.assertEqual(len(activos), 1)
        self.assertTrue(activos[0].novedad_pendiente)
        self.assertEqual(activos[0].semaforo(), 'amarillo')


# ---------------------------------------------------------------------------
# Tests — CSV mixto y caso sin cambios
# ---------------------------------------------------------------------------

class TestDeltaMixto(unittest.TestCase):

    def test_csv_con_multiples_tipos_procesados(self):
        grupo_repo = GrupoRepoEnMemoria([
            _asignacion(docente_id=3, estudiante_id=101),
            _asignacion(docente_id=3, estudiante_id=102),
        ])
        csv = _csv(
            'traslado,101,Juan,5,3',
            'retiro,102,Maria,,3',
            'nueva_asignacion,103,Carlos,7,',
        )
        resultado = _uc(grupo_repo).ejecutar(csv, actor_id=1)
        self.assertTrue(resultado['exito'])
        self.assertEqual(resultado['traslados'],          1)
        self.assertEqual(resultado['retiros'],            1)
        self.assertEqual(resultado['nuevas_asignaciones'], 1)
        self.assertEqual(resultado['procesados'],         3)

    def test_csv_con_fila_invalida_rechaza_todo_sin_tocar_bd(self):
        grupo_repo = GrupoRepoEnMemoria([_asignacion(docente_id=3, estudiante_id=101)])
        csv = _csv(
            'traslado,101,Juan,5,3',   # fila válida
            'tipo_malo,102,Maria,,3',  # fila inválida — tipo desconocido
        )
        resultado = _uc(grupo_repo).ejecutar(csv, actor_id=1)
        self.assertFalse(resultado['exito'])
        # La fila válida NO fue procesada — sigue en el grupo original
        self.assertEqual(len(grupo_repo.listar_por_docente(3)), 1)

    def test_delta_no_toca_estudiantes_no_mencionados(self):
        grupo_repo = GrupoRepoEnMemoria([
            _asignacion(docente_id=3, estudiante_id=101),
            _asignacion(docente_id=3, estudiante_id=999),  # no en el CSV
        ])
        resultado = _uc(grupo_repo).ejecutar(_csv('traslado,101,Juan,5,3'), actor_id=1)
        self.assertTrue(resultado['exito'])
        # Estudiante 999 sigue intacto
        self.assertEqual(len(grupo_repo.listar_por_docente(3)), 1)
        self.assertEqual(grupo_repo.listar_por_docente(3)[0].estudiante_id, 999)


# ---------------------------------------------------------------------------
# Tests — Notificación Coordinador (T#59)
# ---------------------------------------------------------------------------

class TestDeltaCSVNotificacionCoordinador(unittest.TestCase):

    def _setup(self):
        self.grupo_repo     = GrupoRepoEnMemoria([_asignacion(docente_id=3, estudiante_id=102)])
        self.alerta_repo    = AlertaRepoEnMemoria([_alerta_activa(102)])
        self.auditoria_repo = AuditoriaRepoEnMemoria()
        _uc(self.grupo_repo, self.alerta_repo, self.auditoria_repo).ejecutar(
            _csv('retiro,102,Maria Garcia,,3'), actor_id=1
        )

    def test_notificacion_coordinador_evento_registrado(self):
        """Retiro bloqueado genera evento NOTIFICACION_COORDINADOR_RETIRO_BLOQUEADO."""
        self._setup()
        eventos = [log['evento'] for log in self.auditoria_repo.logs]
        self.assertIn('NOTIFICACION_COORDINADOR_RETIRO_BLOQUEADO', eventos)

    def test_notificacion_coordinador_contiene_estudiante_id(self):
        """El detalle de la notificación incluye el estudiante_id correcto."""
        self._setup()
        notif = next(
            log for log in self.auditoria_repo.logs
            if log['evento'] == 'NOTIFICACION_COORDINADOR_RETIRO_BLOQUEADO'
        )
        self.assertEqual(notif['detalle']['estudiante_id'], 102)

    def test_notificacion_coordinador_contiene_nombre_estudiante(self):
        """El detalle incluye el nombre del estudiante."""
        self._setup()
        notif = next(
            log for log in self.auditoria_repo.logs
            if log['evento'] == 'NOTIFICACION_COORDINADOR_RETIRO_BLOQUEADO'
        )
        self.assertIn('nombre', notif['detalle'])
        self.assertEqual(notif['detalle']['nombre'], 'Maria Garcia')

    def test_notificacion_coordinador_contiene_num_alertas(self):
        """El detalle incluye el número de alertas activas."""
        self._setup()
        notif = next(
            log for log in self.auditoria_repo.logs
            if log['evento'] == 'NOTIFICACION_COORDINADOR_RETIRO_BLOQUEADO'
        )
        self.assertGreaterEqual(notif['detalle']['num_alertas'], 1)

    def test_notificacion_coordinador_mensaje_menciona_estudiante(self):
        """El campo 'mensaje' del detalle menciona al estudiante."""
        self._setup()
        notif = next(
            log for log in self.auditoria_repo.logs
            if log['evento'] == 'NOTIFICACION_COORDINADOR_RETIRO_BLOQUEADO'
        )
        self.assertIn('102', notif['detalle']['mensaje'])

    def test_retiro_libre_no_genera_notificacion(self):
        """Sin alertas activas, no se registra ningún evento de auditoría."""
        grupo_repo     = GrupoRepoEnMemoria([_asignacion(docente_id=3, estudiante_id=200)])
        auditoria_repo = AuditoriaRepoEnMemoria()
        _uc(grupo_repo, auditoria_repo=auditoria_repo).ejecutar(
            _csv('retiro,200,Sin Alerta,,3'), actor_id=1
        )
        self.assertEqual(len(auditoria_repo.logs), 0)


if __name__ == '__main__':
    unittest.main()
