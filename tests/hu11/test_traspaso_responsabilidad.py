"""
Tests de aceptación HU-11 — Traspaso de Responsabilidad (Hand-off)
"""

import unittest
from datetime import datetime, timezone, timedelta

from at360.domain.handoff import TraspasoResponsabilidad, HORAS_EXPIRACION
from at360.domain.grupo import GrupoAsignacion
from at360.domain.usuario import Usuario, NivelAcceso, RolUsuario
from at360.ports.repositories import ITraspasoRepository, IGrupoRepository, IAuditoriaRepository
from at360.application.use_cases.traspaso_responsabilidad import (
    IniciarTraspasoUseCase,
    AceptarTraspasoUseCase,
    RechazarTraspasoUseCase,
    PermisoDenegadoError,
    EstudianteNoEnGrupoError,
    TraspasoNoAceptableError,
)


# ---------------------------------------------------------------------------
# Repos en memoria
# ---------------------------------------------------------------------------

class TraspasoRepoEnMemoria(ITraspasoRepository):

    def __init__(self):
        self._data: dict[int, TraspasoResponsabilidad] = {}
        self._next_id = 1

    def crear_traspaso(self, estudiante_id, nombre_estudiante, docente_origen_id, docente_receptor_id):
        ahora = datetime.now(tz=timezone.utc)
        t = TraspasoResponsabilidad(
            id                  = self._next_id,
            estudiante_id       = estudiante_id,
            nombre_estudiante   = nombre_estudiante,
            docente_origen_id   = docente_origen_id,
            docente_receptor_id = docente_receptor_id,
            estado              = 'pendiente',
            creado_en           = ahora,
        )
        self._data[self._next_id] = t
        self._next_id += 1
        return t

    def buscar_por_id(self, traspaso_id):
        if traspaso_id not in self._data:
            raise ValueError(f'Traspaso {traspaso_id} no encontrado.')
        return self._data[traspaso_id]

    def responder_traspaso(self, traspaso_id, nuevo_estado):
        t = self._data[traspaso_id]
        actualizado = TraspasoResponsabilidad(
            id=t.id, estudiante_id=t.estudiante_id, nombre_estudiante=t.nombre_estudiante,
            docente_origen_id=t.docente_origen_id, docente_receptor_id=t.docente_receptor_id,
            estado=nuevo_estado, creado_en=t.creado_en,
            respondido_en=datetime.now(tz=timezone.utc),
        )
        self._data[traspaso_id] = actualizado
        return actualizado

    def listar_pendientes_por_receptor(self, receptor_id):
        return [t for t in self._data.values()
                if t.docente_receptor_id == receptor_id and t.estado == 'pendiente']

    def listar_por_docente_origen(self, docente_id):
        return [t for t in self._data.values() if t.docente_origen_id == docente_id]

    def tiene_traspaso_pendiente(self, estudiante_id: int) -> bool:
        return any(
            t.estudiante_id == estudiante_id and t.estado == 'pendiente'
            for t in self._data.values()
        )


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
                    activo=False,
                )
                self._data[i] = removida
                return removida
        raise ValueError(f'Estudiante {estudiante_id} no en grupo de docente {docente_id}')

    def crear_asignacion(self, docente_id, estudiante_id, nombre_estudiante):
        nueva = GrupoAsignacion(
            id=None, docente_id=docente_id, estudiante_id=estudiante_id,
            nombre_estudiante=nombre_estudiante,
            confirmado_en=None, vigente_hasta=None, activo=True,
        )
        self._data.append(nueva)
        return nueva

    def tiene_confirmacion_vigente(self, docente_id):
        return False


class AuditoriaRepoEnMemoria(IAuditoriaRepository):

    def __init__(self):
        self.logs = []

    def registrar(self, actor_correo, evento, detalle):
        self.logs.append({'actor': actor_correo, 'evento': evento, 'detalle': detalle})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _docente(id=1):
    return Usuario(id=id, correo=f'docente{id}@ied.co', nombre_completo=f'Docente {id}',
                   rol=RolUsuario.DOCENTE, sede_id=1, nivel_acceso=NivelAcceso.DOCENTE)


def _coordinador():
    return Usuario(id=10, correo='coord@ied.co', nombre_completo='Coordinador',
                   rol=RolUsuario.COORDINADOR, sede_id=1, nivel_acceso=NivelAcceso.COORDINADOR)


def _asignacion(docente_id=1, estudiante_id=20):
    return GrupoAsignacion(
        id=estudiante_id, docente_id=docente_id, estudiante_id=estudiante_id,
        nombre_estudiante=f'Estudiante {estudiante_id}',
        confirmado_en=None, vigente_hasta=None, activo=True,
    )


def _traspaso_viejo(origen_id=1, receptor_id=2, estudiante_id=20):
    """Traspaso creado hace más de 48 h — ya expirado."""
    return TraspasoResponsabilidad(
        id=99, estudiante_id=estudiante_id, nombre_estudiante='Estudiante 20',
        docente_origen_id=origen_id, docente_receptor_id=receptor_id,
        estado='pendiente',
        creado_en=datetime.now(tz=timezone.utc) - timedelta(hours=HORAS_EXPIRACION + 1),
    )


# ---------------------------------------------------------------------------
# Tests de dominio — TraspasoResponsabilidad
# ---------------------------------------------------------------------------

class TestDominioTraspaso(unittest.TestCase):

    def test_traspaso_nuevo_estado_es_pendiente(self):
        t = TraspasoResponsabilidad(
            id=1, estudiante_id=20, nombre_estudiante='Test',
            docente_origen_id=1, docente_receptor_id=2,
            estado='pendiente', creado_en=datetime.now(tz=timezone.utc),
        )
        self.assertEqual(t.estado, 'pendiente')
        self.assertTrue(t.puede_ser_respondido())

    def test_traspaso_vencido_esta_expirado(self):
        t = _traspaso_viejo()
        self.assertTrue(t.esta_expirado())
        self.assertFalse(t.puede_ser_respondido())

    def test_traspaso_reciente_no_esta_expirado(self):
        t = TraspasoResponsabilidad(
            id=1, estudiante_id=20, nombre_estudiante='Test',
            docente_origen_id=1, docente_receptor_id=2,
            estado='pendiente',
            creado_en=datetime.now(tz=timezone.utc) - timedelta(hours=24),
        )
        self.assertFalse(t.esta_expirado())
        self.assertTrue(t.puede_ser_respondido())


# ---------------------------------------------------------------------------
# Tests — IniciarTraspasoUseCase
# ---------------------------------------------------------------------------

class TestIniciarTraspaso(unittest.TestCase):

    def _uc(self, asignaciones=None):
        return IniciarTraspasoUseCase(
            traspaso_repo = TraspasoRepoEnMemoria(),
            grupo_repo    = GrupoRepoEnMemoria(asignaciones or [_asignacion()]),
        )

    def test_docente_puede_iniciar_traspaso(self):
        traspaso = self._uc().ejecutar(_docente(1), estudiante_id=20, docente_receptor_id=2)
        self.assertEqual(traspaso.estado, 'pendiente')
        self.assertEqual(traspaso.docente_origen_id, 1)
        self.assertEqual(traspaso.docente_receptor_id, 2)
        self.assertEqual(traspaso.estudiante_id, 20)

    def test_coordinador_no_puede_iniciar_traspaso_sin_grupo(self):
        with self.assertRaises(EstudianteNoEnGrupoError):
            self._uc().ejecutar(_coordinador(), estudiante_id=20, docente_receptor_id=2)

    def test_estudiante_no_en_grupo_lanza_error(self):
        with self.assertRaises(EstudianteNoEnGrupoError):
            self._uc().ejecutar(_docente(1), estudiante_id=99, docente_receptor_id=2)

    def test_traspaso_almacena_nombre_estudiante(self):
        traspaso = self._uc().ejecutar(_docente(1), estudiante_id=20, docente_receptor_id=2)
        self.assertEqual(traspaso.nombre_estudiante, 'Estudiante 20')


# ---------------------------------------------------------------------------
# Tests — AceptarTraspasoUseCase
# ---------------------------------------------------------------------------

class TestAceptarTraspaso(unittest.TestCase):

    def _setup(self):
        self.traspaso_repo  = TraspasoRepoEnMemoria()
        self.grupo_repo     = GrupoRepoEnMemoria([_asignacion(docente_id=1, estudiante_id=20)])
        self.auditoria_repo = AuditoriaRepoEnMemoria()
        # Docente 1 inicia traspaso hacia Docente 2
        self.traspaso = self.traspaso_repo.crear_traspaso(
            estudiante_id=20, nombre_estudiante='Estudiante 20',
            docente_origen_id=1, docente_receptor_id=2,
        )
        return AceptarTraspasoUseCase(self.traspaso_repo, self.grupo_repo, self.auditoria_repo)

    def test_receptor_acepta_traspaso(self):
        uc = self._setup()
        resultado = uc.ejecutar(_docente(2), self.traspaso.id)
        self.assertEqual(resultado.estado, 'aceptado')

    def test_aceptar_transfiere_estudiante_al_receptor(self):
        uc = self._setup()
        uc.ejecutar(_docente(2), self.traspaso.id)
        # Origen ya no tiene al estudiante
        self.assertEqual(self.grupo_repo.listar_por_docente(1), [])
        # Receptor sí lo tiene
        grupo_receptor = self.grupo_repo.listar_por_docente(2)
        self.assertEqual(len(grupo_receptor), 1)
        self.assertEqual(grupo_receptor[0].estudiante_id, 20)

    def test_aceptar_registra_log_auditoria(self):
        uc = self._setup()
        uc.ejecutar(_docente(2), self.traspaso.id)
        self.assertEqual(len(self.auditoria_repo.logs), 1)
        self.assertEqual(self.auditoria_repo.logs[0]['evento'], 'TRASPASO_ACEPTADO')

    def test_receptor_equivocado_no_puede_aceptar(self):
        uc = self._setup()
        with self.assertRaises(PermisoDenegadoError):
            uc.ejecutar(_docente(99), self.traspaso.id)  # id 99 no es el receptor

    def test_aceptar_traspaso_ya_aceptado_lanza_error(self):
        uc = self._setup()
        uc.ejecutar(_docente(2), self.traspaso.id)
        with self.assertRaises(TraspasoNoAceptableError):
            uc.ejecutar(_docente(2), self.traspaso.id)


# ---------------------------------------------------------------------------
# Tests — RechazarTraspasoUseCase
# ---------------------------------------------------------------------------

class TestRechazarTraspaso(unittest.TestCase):

    def _setup(self):
        self.traspaso_repo  = TraspasoRepoEnMemoria()
        self.auditoria_repo = AuditoriaRepoEnMemoria()
        self.traspaso = self.traspaso_repo.crear_traspaso(
            estudiante_id=20, nombre_estudiante='Estudiante 20',
            docente_origen_id=1, docente_receptor_id=2,
        )
        return RechazarTraspasoUseCase(self.traspaso_repo, self.auditoria_repo)

    def test_receptor_rechaza_traspaso(self):
        uc = self._setup()
        resultado = uc.ejecutar(_docente(2), self.traspaso.id)
        self.assertEqual(resultado.estado, 'rechazado')

    def test_rechazar_registra_log_auditoria(self):
        uc = self._setup()
        uc.ejecutar(_docente(2), self.traspaso.id)
        self.assertEqual(self.auditoria_repo.logs[0]['evento'], 'TRASPASO_RECHAZADO')

    def test_receptor_equivocado_no_puede_rechazar(self):
        uc = self._setup()
        with self.assertRaises(PermisoDenegadoError):
            uc.ejecutar(_docente(99), self.traspaso.id)

    def test_rechazar_traspaso_ya_respondido_lanza_error(self):
        uc = self._setup()
        uc.ejecutar(_docente(2), self.traspaso.id)
        with self.assertRaises(TraspasoNoAceptableError):
            uc.ejecutar(_docente(2), self.traspaso.id)


if __name__ == '__main__':
    unittest.main()
