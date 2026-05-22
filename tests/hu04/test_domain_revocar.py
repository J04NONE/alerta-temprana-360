"""
Tests de dominio HU-04 — Revocación del Acceso de un Padre de Familia
Tests puros sin base de datos; usan repos en memoria.
"""

import unittest
from datetime import datetime, timezone

from at360.application.commands.revocar_acceso import (
    RevocarAccesoCommand,
    RevocarAccesoHandler,
    RazonDemasiadoCortaError,
    VinculoNoEncontradoError,
)
from at360.domain.vinculo import VinculoPadreEstudiante
from at360.ports.repositories import IAuditoriaRepository, IUsuarioRepository, IVinculoRepository


# ---------------------------------------------------------------------------
# Repos en memoria (mocks sin Django)
# ---------------------------------------------------------------------------

class VinculoRepoEnMemoria(IVinculoRepository):

    def __init__(self, vinculos=None):
        self._vinculos = list(vinculos or [])

    def guardar(self, vinculo):
        self._vinculos.append(vinculo)
        return vinculo

    def buscar_activo_por_padre(self, padre_id):
        for v in self._vinculos:
            if v.padre_id == padre_id and v.activo:
                return v
        return None

    def revocar_padre(self, padre_id, razon):
        nuevos = []
        revocado = None
        for v in self._vinculos:
            if v.padre_id == padre_id and v.activo:
                revocado = VinculoPadreEstudiante(
                    id=v.id,
                    padre_id=v.padre_id,
                    estudiante_id=v.estudiante_id,
                    vinculado_en=v.vinculado_en,
                    activo=False,
                )
                nuevos.append(revocado)
            else:
                nuevos.append(v)
        self._vinculos = nuevos
        return revocado


class UsuarioRepoEnMemoria(IUsuarioRepository):

    def __init__(self):
        self.desactivados = []

    def guardar(self, usuario):
        return usuario

    def existe_por_correo(self, correo):
        return False

    def desactivar(self, usuario_id):
        self.desactivados.append(usuario_id)

    def actualizar_contrasena(self, correo, nueva_contrasena):
        pass


class AuditoriaRepoEnMemoria(IAuditoriaRepository):

    def __init__(self):
        self.registros = []

    def registrar(self, actor_correo, evento, detalle):
        self.registros.append({'actor': actor_correo, 'evento': evento, 'detalle': detalle})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _vinculo_activo(padre_id=10, estudiante_id=42):
    return VinculoPadreEstudiante(
        id=1,
        padre_id=padre_id,
        estudiante_id=estudiante_id,
        vinculado_en=datetime.now(tz=timezone.utc),
        activo=True,
    )


def _handler(vinculo_repo, usuario_repo=None, auditoria_repo=None):
    return RevocarAccesoHandler(
        vinculo_repo=vinculo_repo,
        usuario_repo=usuario_repo or UsuarioRepoEnMemoria(),
        auditoria_repo=auditoria_repo or AuditoriaRepoEnMemoria(),
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestRevocarAccesoHandler(unittest.TestCase):

    def test_revocacion_exitosa_marca_vinculo_inactivo(self):
        """
        Dado un vínculo activo para padre_id=10
        Cuando el coordinador lo revoca con razón suficiente
        Entonces el vínculo queda con activo=False
        """
        vinculo_repo = VinculoRepoEnMemoria([_vinculo_activo(padre_id=10)])
        handler = _handler(vinculo_repo)

        command = RevocarAccesoCommand(
            padre_id=10,
            razon='Padre solicitó retiro voluntario del colegio.',
            coordinador_correo='coord@ied.co',
        )
        resultado = handler.handle(command)

        self.assertFalse(resultado.activo)
        self.assertEqual(resultado.padre_id, 10)

    def test_revocacion_desactiva_usuario(self):
        """
        Cuando se revoca el acceso, el usuario queda desactivado.
        """
        vinculo_repo = VinculoRepoEnMemoria([_vinculo_activo(padre_id=10)])
        usuario_repo = UsuarioRepoEnMemoria()
        handler = _handler(vinculo_repo, usuario_repo=usuario_repo)

        command = RevocarAccesoCommand(
            padre_id=10,
            razon='Padre solicitó retiro voluntario del colegio.',
            coordinador_correo='coord@ied.co',
        )
        handler.handle(command)

        self.assertIn(10, usuario_repo.desactivados)

    def test_revocacion_registra_auditoria(self):
        """
        Cuando se revoca el acceso, debe quedar un registro PADRE_ACCESO_REVOCADO.
        """
        vinculo_repo = VinculoRepoEnMemoria([_vinculo_activo(padre_id=10, estudiante_id=42)])
        auditoria_repo = AuditoriaRepoEnMemoria()
        handler = _handler(vinculo_repo, auditoria_repo=auditoria_repo)

        command = RevocarAccesoCommand(
            padre_id=10,
            razon='Padre solicitó retiro voluntario del colegio.',
            coordinador_correo='coord@ied.co',
        )
        handler.handle(command)

        self.assertEqual(len(auditoria_repo.registros), 1)
        registro = auditoria_repo.registros[0]
        self.assertEqual(registro['evento'], 'PADRE_ACCESO_REVOCADO')
        self.assertEqual(registro['detalle']['padre_id'], 10)
        self.assertEqual(registro['detalle']['estudiante_id'], 42)
        self.assertEqual(registro['actor'], 'coord@ied.co')

    def test_razon_demasiado_corta_lanza_error(self):
        """
        Cuando la razón tiene menos de 20 caracteres, lanza RazonDemasiadoCortaError.
        """
        vinculo_repo = VinculoRepoEnMemoria([_vinculo_activo()])
        handler = _handler(vinculo_repo)

        command = RevocarAccesoCommand(
            padre_id=10,
            razon='Corta',
            coordinador_correo='coord@ied.co',
        )
        with self.assertRaises(RazonDemasiadoCortaError):
            handler.handle(command)

    def test_padre_sin_vinculo_activo_lanza_error(self):
        """
        Cuando no existe un vínculo activo para ese padre_id, lanza VinculoNoEncontradoError.
        """
        vinculo_repo = VinculoRepoEnMemoria([])
        handler = _handler(vinculo_repo)

        command = RevocarAccesoCommand(
            padre_id=99,
            razon='Padre solicitó retiro voluntario del colegio.',
            coordinador_correo='coord@ied.co',
        )
        with self.assertRaises(VinculoNoEncontradoError):
            handler.handle(command)
