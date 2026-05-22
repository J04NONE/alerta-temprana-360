"""
Tests de aceptacion HU-08 — Visto Bueno del Coordinador (Log ALERTA_VALIDADA)
"""
import unittest
from datetime import datetime, timezone

from at360.domain.alerta import Alerta
from at360.domain.usuario import Usuario, NivelAcceso, RolUsuario
from at360.ports.repositories import IAlertaRepository, IAuditoriaRepository
from at360.application.use_cases.registrar_log_validacion import RegistrarLogValidacionUseCase


class AlertaRepoEnMemoria(IAlertaRepository):

    def __init__(self, alertas=None):
        self._alertas = {a.id: a for a in (alertas or [])}
        self._log_estados = {}

    def guardar(self, alerta): return alerta
    def listar_por_estudiante(self, eid): return []
    def listar_activas_por_criticidad(self): return []

    def buscar_por_id(self, alerta_id):
        alerta = self._alertas.get(alerta_id)
        if alerta is None:
            raise ValueError(f'Alerta {alerta_id} no encontrada')
        return alerta
    def actualizar_ultimo_seguimiento(self, alerta_id, timestamp): pass

    def buscar_por_id(self, alerta_id):
        if alerta_id not in self._alertas:
            raise ValueError(f'Alerta {alerta_id} no encontrada')
        return self._alertas[alerta_id]

    def actualizar_estado(self, alerta_id, nuevo_estado):
        alerta = self._alertas[alerta_id]
        actualizada = Alerta(
            id=alerta.id, modulo=alerta.modulo, estado=nuevo_estado,
            nivel_riesgo=alerta.nivel_riesgo, descripcion=alerta.descripcion,
            estudiante_id=alerta.estudiante_id, docente_id=alerta.docente_id,
            timestamp=alerta.timestamp,
        )
        self._alertas[alerta_id] = actualizada
        self._log_estados[alerta_id] = nuevo_estado
        return actualizada


class AuditoriaRepoEnMemoria(IAuditoriaRepository):

    def __init__(self):
        self.logs = []

    def registrar(self, actor_correo, evento, detalle):
        self.logs.append({'actor': actor_correo, 'evento': evento, 'detalle': detalle})


def _coordinador():
    return Usuario(id=2, correo='coord@ied.co', nombre_completo='Coordinador',
                   rol=RolUsuario.COORDINADOR, sede_id=1, nivel_acceso=NivelAcceso.COORDINADOR)
    return Usuario(
        id=2, correo='coord@ied.co', nombre_completo='Coordinador',
        rol=RolUsuario.COORDINADOR, sede_id=1, nivel_acceso=NivelAcceso.COORDINADOR
    )


def _alerta_activa():
    return Alerta(
        id=1, modulo='MOD-01', estado='activa', nivel_riesgo='critico',
        descripcion='Descripcion del incidente',
        estudiante_id=10, docente_id=5,
        timestamp=datetime.now(tz=timezone.utc),
    )


class TestRegistrarLogValidacion(unittest.TestCase):

    def _uc(self, alertas=None):
        self.alerta_repo = AlertaRepoEnMemoria(alertas or [_alerta_activa()])
        self.auditoria_repo = AuditoriaRepoEnMemoria()
        return RegistrarLogValidacionUseCase(
            alerta_repo=self.alerta_repo,
            auditoria_repo=self.auditoria_repo,
        )

    def test_validar_alerta_retorna_hash_sha256(self):
        resultado = self._uc().ejecutar(1, _coordinador())
        self.alerta_repo    = AlertaRepoEnMemoria(alertas or [_alerta_activa()])
        self.auditoria_repo = AuditoriaRepoEnMemoria()
        return RegistrarLogValidacionUseCase(
            alerta_repo    = self.alerta_repo,
            auditoria_repo = self.auditoria_repo,
        )

    def test_validar_alerta_retorna_hash_sha256(self):
        resultado = self._uc().ejecutar(1, _coordinador(), pin_hash='a'*64)
        self.assertIn('hash_sha256', resultado)
        self.assertEqual(len(resultado['hash_sha256']), 64)

    def test_validar_alerta_cambia_estado_a_validada(self):
        uc = self._uc()
        uc.ejecutar(1, _coordinador())
        uc.ejecutar(1, _coordinador(), pin_hash='a'*64)
        self.assertEqual(self.alerta_repo._alertas[1].estado, 'validada')

    def test_validar_registra_log_de_auditoria(self):
        uc = self._uc()
        uc.ejecutar(1, _coordinador())
        uc.ejecutar(1, _coordinador(), pin_hash='a'*64)
        self.assertEqual(len(self.auditoria_repo.logs), 1)
        log = self.auditoria_repo.logs[0]
        self.assertEqual(log['evento'], 'ALERTA_VALIDADA')
        self.assertEqual(log['actor'], 'coord@ied.co')

    def test_log_incluye_hash_en_detalle(self):
        uc = self._uc()
        resultado = uc.ejecutar(1, _coordinador())
        resultado = uc.ejecutar(1, _coordinador(), pin_hash='a'*64)
        log = self.auditoria_repo.logs[0]
        self.assertEqual(log['detalle']['hash_sha256'], resultado['hash_sha256'])

    def test_alerta_inexistente_lanza_value_error(self):
        uc = self._uc(alertas=[])
        with self.assertRaises(ValueError):
            uc.ejecutar(999, _coordinador())

    def test_resultado_incluye_mensaje_y_exito(self):
        resultado = self._uc().ejecutar(1, _coordinador())
        self.assertTrue(resultado['exito'])
        self.assertIn('mensaje', resultado)


if __name__ == '__main__':
    unittest.main()
            uc.ejecutar(999, _coordinador(), pin_hash='a'*64)

    def test_resultado_incluye_mensaje_y_exito(self):
        resultado = self._uc().ejecutar(1, _coordinador(), pin_hash='a'*64)
        self.assertTrue(resultado['exito'])
        self.assertIn('mensaje', resultado)

    def test_log_incluye_pin_hash_en_detalle(self):
        """El pin_hash debe quedar registrado en el detalle del log (Ley 1581)."""
        uc = self._uc()
        uc.ejecutar(1, _coordinador(), pin_hash='a'*64)
        log = self.auditoria_repo.logs[0]
        self.assertIn('pin_hash', log['detalle'])
        self.assertEqual(log['detalle']['pin_hash'], 'a'*64)

    def test_alerta_ya_validada_lanza_error(self):
        """Una alerta en estado 'validada' no puede volver a validarse."""
        alerta_validada = Alerta(
            id=2, modulo='MOD-01', estado='validada', nivel_riesgo='critico',
            descripcion='Ya validada', estudiante_id=10, docente_id=5,
            timestamp=datetime.now(tz=timezone.utc),
        )
        uc = self._uc(alertas=[alerta_validada])
        with self.assertRaises(ValueError):
            uc.ejecutar(2, _coordinador(), pin_hash='a'*64)

    def test_alerta_cerrada_lanza_error(self):
        """Una alerta cerrada no puede validarse."""
        alerta_cerrada = Alerta(
            id=3, modulo='MOD-02', estado='cerrada', nivel_riesgo='alto',
            descripcion='Cerrada', estudiante_id=11, docente_id=5,
            timestamp=datetime.now(tz=timezone.utc),
        )
        uc = self._uc(alertas=[alerta_cerrada])
        with self.assertRaises(ValueError):
            uc.ejecutar(3, _coordinador(), pin_hash='a'*64)


if __name__ == '__main__':
    unittest.main()
