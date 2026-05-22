"""
Feature: Vinculación de Padre mediante OTP (HU-02)
Eje: Ley 1581 Habeas Data — el token raw JAMÁS se persiste en base de datos.

Todos los tests de este módulo son puro Python: sin Django, sin DB, sin red.
Los repositorios in-memory inyectan dependencias vía constructor (Hexagonal / Ports & Adapters).
"""

import hashlib
import unittest
from datetime import datetime, timedelta, timezone

from at360.domain.usuario import NivelAcceso, RolUsuario
from at360.domain.vinculo import TokenOTP, VinculoPadreEstudiante
from at360.application.commands.generar_otp import GenerarOTPCommand, GenerarOTPHandler
from at360.application.commands.vincular_padre import (
    TokenInvalidoError,
    TokenVencidoError,
    TokenYaUtilizadoError,
    VincularPadreCommand,
    VincularPadreHandler,
)
from at360.ports.repositories import (
    IAuditoriaRepository,
    IOTPTokenRepository,
    IUsuarioRepository,
    IVinculoRepository,
)


# ---------------------------------------------------------------------------
# Implementaciones in-memory de los puertos (no Django, no DB)
# ---------------------------------------------------------------------------

class InMemoryOTPRepository(IOTPTokenRepository):
    def __init__(self):
        self._store: dict[int, TokenOTP] = {}
        self._next_id = 1

    def guardar(self, token: TokenOTP) -> TokenOTP:
        saved = TokenOTP(
            id=self._next_id,
            token_hash=token.token_hash,
            estudiante_id=token.estudiante_id,
            valid_until=token.valid_until,
            usado=token.usado,
        )
        self._store[self._next_id] = saved
        self._next_id += 1
        return saved

    def buscar_por_hash(self, token_hash: str) -> TokenOTP | None:
        return next((t for t in self._store.values() if t.token_hash == token_hash), None)

    def marcar_usado(self, token_id: int) -> TokenOTP:
        otp = self._store[token_id]
        marcado = TokenOTP(
            id=otp.id,
            token_hash=otp.token_hash,
            estudiante_id=otp.estudiante_id,
            valid_until=otp.valid_until,
            usado=True,
        )
        self._store[token_id] = marcado
        return marcado


class InMemoryUsuarioRepository(IUsuarioRepository):
    def __init__(self):
        from at360.domain.usuario import Usuario
        self._store: dict[int, Usuario] = {}
        self._next_id = 1

    def guardar(self, usuario):
        from at360.domain.usuario import Usuario
        saved = Usuario(
            id=self._next_id,
            correo=usuario.correo,
            nombre_completo=usuario.nombre_completo,
            rol=usuario.rol,
            sede_id=usuario.sede_id,
            nivel_acceso=usuario.nivel_acceso,
        )
        self._store[self._next_id] = saved
        self._next_id += 1
        return saved

    def existe_por_correo(self, correo: str) -> bool:
        return any(u.correo == correo for u in self._store.values())

    def desactivar(self, usuario_id: int) -> None:
        # HU-02 no requiere desactivacion; se implementa para cumplir el contrato del puerto.
        pass

    def actualizar_contrasena(self, correo: str, nueva_contrasena: str) -> None:
        pass


class InMemoryVinculoRepository(IVinculoRepository):
    def __init__(self):
        self._store: dict[int, VinculoPadreEstudiante] = {}
        self._next_id = 1

    def guardar(self, vinculo: VinculoPadreEstudiante) -> VinculoPadreEstudiante:
        saved = VinculoPadreEstudiante(
            id=self._next_id,
            padre_id=vinculo.padre_id,
            estudiante_id=vinculo.estudiante_id,
            vinculado_en=vinculo.vinculado_en,
        )
        self._store[self._next_id] = saved
        self._next_id += 1
        return saved

    def revocar_padre(self, padre_id: int, razon: str) -> VinculoPadreEstudiante:
        for key, vinculo in self._store.items():
            if vinculo.padre_id == padre_id:
                del self._store[key]
                return vinculo
        raise KeyError(f"No existe vinculo activo para padre_id={padre_id}")

    def buscar_activo_por_padre(self, padre_id: int) -> VinculoPadreEstudiante | None:
        return next((v for v in self._store.values() if v.padre_id == padre_id), None)


class InMemoryAuditoriaRepository(IAuditoriaRepository):
    def __init__(self):
        self.logs: list[dict] = []

    def registrar(self, actor_correo: str, evento: str, detalle: dict) -> None:
        self.logs.append({'actor': actor_correo, 'evento': evento, 'detalle': detalle})


# ---------------------------------------------------------------------------
# Scenario 7-8: Invariantes del dominio — entidad TokenOTP
# ---------------------------------------------------------------------------

class TestTokenOTPDomainEntity(unittest.TestCase):

    def test_token_otp_es_inmutable(self):
        """
        Dado un TokenOTP creado en memoria
        Cuando se intenta modificar su campo 'usado'
        Entonces Python lanza AttributeError (dataclass frozen=True — Ley 1581)
        """
        otp = TokenOTP(
            id=1,
            token_hash='abc123hash',
            estudiante_id=42,
            valid_until=datetime.now(tz=timezone.utc) + timedelta(hours=72),
            usado=False,
        )
        with self.assertRaises(AttributeError):
            otp.usado = True  # type: ignore[misc]

    def test_esta_vencido_retorna_true_cuando_expiro(self):
        """
        Dado un TokenOTP con valid_until en el pasado
        Cuando se llama esta_vencido(ahora)
        Entonces retorna True
        """
        otp = TokenOTP(
            id=1, token_hash='x', estudiante_id=1,
            valid_until=datetime.now(tz=timezone.utc) - timedelta(seconds=1),
            usado=False,
        )
        self.assertTrue(otp.esta_vencido(datetime.now(tz=timezone.utc)))

    def test_esta_vencido_retorna_false_cuando_vigente(self):
        """
        Dado un TokenOTP con valid_until en el futuro
        Cuando se llama esta_vencido(ahora)
        Entonces retorna False
        """
        otp = TokenOTP(
            id=1, token_hash='x', estudiante_id=1,
            valid_until=datetime.now(tz=timezone.utc) + timedelta(hours=72),
            usado=False,
        )
        self.assertFalse(otp.esta_vencido(datetime.now(tz=timezone.utc)))


# ---------------------------------------------------------------------------
# Scenarios 1-2: GenerarOTPCommand
# ---------------------------------------------------------------------------

class TestGenerarOTPCommand(unittest.TestCase):

    def setUp(self):
        self.otp_repo = InMemoryOTPRepository()
        self.generar_handler = GenerarOTPHandler(otp_repo=self.otp_repo)

    def test_retorna_token_raw_y_almacena_solo_hash(self):
        """
        Scenario 1:
        Dado que el Administrador solicita un OTP para el estudiante 42
        Cuando GenerarOTPHandler procesa el comando
        Entonces el sistema retorna el token raw al llamador
        Y en el repositorio solo se guarda el SHA-256 hash (NUNCA el raw — Ley 1581)
        """
        raw_token = self.generar_handler.handle(GenerarOTPCommand(estudiante_id=42))

        self.assertIsNotNone(raw_token)
        self.assertGreater(len(raw_token), 0)

        expected_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        stored_otp = self.otp_repo.buscar_por_hash(expected_hash)

        self.assertIsNotNone(stored_otp)
        self.assertNotEqual(stored_otp.token_hash, raw_token)  # CRÍTICO: hash ≠ raw

    def test_hash_almacenado_es_sha256_del_raw(self):
        """
        Y el hash almacenado es SHA-256 del token raw (verificable y reproducible)
        """
        raw_token = self.generar_handler.handle(GenerarOTPCommand(estudiante_id=10))
        expected_hash = hashlib.sha256(raw_token.encode()).hexdigest()

        stored_otp = self.otp_repo.buscar_por_hash(expected_hash)
        self.assertEqual(stored_otp.token_hash, expected_hash)

    def test_vigencia_es_72_horas(self):
        """
        Y el token tiene una vigencia de exactamente 72 horas desde su creación
        """
        ahora = datetime.now(tz=timezone.utc)
        raw_token = self.generar_handler.handle(GenerarOTPCommand(estudiante_id=5))
        hash_ = hashlib.sha256(raw_token.encode()).hexdigest()

        otp = self.otp_repo.buscar_por_hash(hash_)
        delta = otp.valid_until - ahora

        self.assertGreater(delta, timedelta(hours=71, minutes=59))
        self.assertLessEqual(delta, timedelta(hours=72, seconds=5))

    def test_token_recien_generado_no_esta_usado(self):
        """
        Y el token recién creado tiene usado=False
        """
        raw_token = self.generar_handler.handle(GenerarOTPCommand(estudiante_id=7))
        hash_ = hashlib.sha256(raw_token.encode()).hexdigest()

        otp = self.otp_repo.buscar_por_hash(hash_)
        self.assertFalse(otp.usado)

    def test_dos_invocaciones_generan_tokens_distintos(self):
        """
        Scenario 2:
        Dado que el Administrador genera dos OTPs para el mismo estudiante
        Cuando se comparan los tokens raw
        Entonces son distintos (entropía criptográfica — secrets.token_urlsafe)
        """
        raw1 = self.generar_handler.handle(GenerarOTPCommand(estudiante_id=1))
        raw2 = self.generar_handler.handle(GenerarOTPCommand(estudiante_id=1))
        self.assertNotEqual(raw1, raw2)


# ---------------------------------------------------------------------------
# Scenarios 3-6: VincularPadreCommand
# ---------------------------------------------------------------------------

class TestVincularPadreCommand(unittest.TestCase):

    def setUp(self):
        self.otp_repo = InMemoryOTPRepository()
        self.usuario_repo = InMemoryUsuarioRepository()
        self.vinculo_repo = InMemoryVinculoRepository()
        self.auditoria_repo = InMemoryAuditoriaRepository()
        self.vincular_handler = VincularPadreHandler(
            otp_repo=self.otp_repo,
            usuario_repo=self.usuario_repo,
            vinculo_repo=self.vinculo_repo,
            auditoria_repo=self.auditoria_repo,
        )

    def _seed_otp(
        self,
        otp_repo: InMemoryOTPRepository,
        raw_token: str,
        estudiante_id: int,
        usado: bool = False,
        horas_restantes: float = 72.0,
    ) -> TokenOTP:
        """Inserta un OTP directamente en el repo in-memory para preparar los tests."""
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        otp = TokenOTP(
            id=None,
            token_hash=token_hash,
            estudiante_id=estudiante_id,
            valid_until=datetime.now(tz=timezone.utc) + timedelta(hours=horas_restantes),
            usado=usado,
        )
        return otp_repo.guardar(otp)

    def test_vinculacion_exitosa_crea_padre_con_rol_y_nivel_correcto(self):
        """
        Scenario 3 (parte 1):
        Dado un OTP válido para el estudiante 42
        Cuando Carlos Rodríguez lo usa con su correo
        Entonces se crea la cuenta Padre con rol='Padre' y nivel_acceso=1
        """
        self._seed_otp(self.otp_repo, 'token-valido-001', estudiante_id=42)

        padre, _ = self.vincular_handler.handle(VincularPadreCommand(
            raw_token='token-valido-001',
            correo_padre='carlos.padre@gmail.com',
            nombre_padre='Carlos Rodríguez',
            sede_id=1,
        ))

        self.assertEqual(padre.rol, RolUsuario.PADRE)
        self.assertEqual(padre.nivel_acceso, NivelAcceso.ESTUDIANTE)
        self.assertEqual(padre.correo, 'carlos.padre@gmail.com')
        self.assertIsNotNone(padre.id)

    def test_vinculacion_exitosa_crea_vinculo_padre_estudiante(self):
        """
        Scenario 3 (parte 2):
        Y se crea el vínculo entre el padre y el estudiante 42
        """
        self._seed_otp(self.otp_repo, 'token-vinculo-002', estudiante_id=42)

        padre, vinculo = self.vincular_handler.handle(VincularPadreCommand(
            raw_token='token-vinculo-002',
            correo_padre='mama@gmail.com',
            nombre_padre='Mamá Ejemplo',
            sede_id=2,
        ))

        self.assertEqual(vinculo.estudiante_id, 42)
        self.assertEqual(vinculo.padre_id, padre.id)
        self.assertIsNotNone(vinculo.id)

    def test_vinculacion_exitosa_marca_otp_como_usado(self):
        """
        Scenario 3 (parte 3):
        Y el OTP queda marcado como usado=True — no puede reutilizarse
        """
        raw_token = 'token-marcar-003'
        self._seed_otp(self.otp_repo, raw_token, estudiante_id=10)

        self.vincular_handler.handle(VincularPadreCommand(
            raw_token=raw_token,
            correo_padre='padre@gmail.com',
            nombre_padre='Padre Marcado',
            sede_id=1,
        ))

        hash_ = hashlib.sha256(raw_token.encode()).hexdigest()
        otp_actualizado = self.otp_repo.buscar_por_hash(hash_)
        self.assertTrue(otp_actualizado.usado)

    def test_vinculacion_exitosa_genera_log_auditoria(self):
        """
        Scenario 3 (parte 4):
        Y se genera un log de auditoría con el evento PADRE_VINCULADO
        """
        self._seed_otp(self.otp_repo, 'token-audit-004', estudiante_id=15)

        self.vincular_handler.handle(VincularPadreCommand(
            raw_token='token-audit-004',
            correo_padre='mama.auditada@example.com',
            nombre_padre='Mamá Auditada',
            sede_id=2,
        ))

        self.assertEqual(len(self.auditoria_repo.logs), 1)
        log = self.auditoria_repo.logs[0]
        self.assertEqual(log['evento'], 'PADRE_VINCULADO')
        self.assertEqual(log['detalle']['estudiante_id'], 15)
        self.assertEqual(log['detalle']['padre_correo'], 'mama.auditada@example.com')

    def test_token_invalido_lanza_TokenInvalidoError(self):
        """
        Scenario 4:
        Dado que el padre ingresa un token que no existe en el sistema
        Cuando intenta vincularse
        Entonces el sistema rechaza con TokenInvalidoError
        """
        with self.assertRaises(TokenInvalidoError) as ctx:
            self.vincular_handler.handle(VincularPadreCommand(
                raw_token='token-inexistente-xyz',
                correo_padre='nadie@gmail.com',
                nombre_padre='Nadie',
                sede_id=1,
            ))
        mensaje = str(ctx.exception).lower()
        self.assertTrue('no existe' in mensaje or 'válido' in mensaje)

    def test_token_vencido_lanza_TokenVencidoError(self):
        """
        Scenario 5:
        Dado un OTP cuya valid_until ya pasó (más de 72 horas)
        Cuando el padre intenta usarlo
        Entonces el sistema rechaza con TokenVencidoError
        """
        self._seed_otp(self.otp_repo, 'token-expirado-005', estudiante_id=20, horas_restantes=-1)

        with self.assertRaises(TokenVencidoError) as ctx:
            self.vincular_handler.handle(VincularPadreCommand(
                raw_token='token-expirado-005',
                correo_padre='llegotarde@gmail.com',
                nombre_padre='Llegó Tarde',
                sede_id=1,
            ))
        self.assertEqual(
            str(ctx.exception),
            'El token de vinculación ha vencido. Solicite uno nuevo en la institución.',
        )

    def test_token_ya_usado_lanza_TokenYaUtilizadoError(self):
        """
        Scenario 6:
        Dado un OTP con usado=True (ya fue procesado exitosamente antes)
        Cuando alguien intenta reutilizarlo
        Entonces el sistema rechaza con TokenYaUtilizadoError
        """
        self._seed_otp(self.otp_repo, 'token-ya-usado-006', estudiante_id=30, usado=True)

        with self.assertRaises(TokenYaUtilizadoError) as ctx:
            self.vincular_handler.handle(VincularPadreCommand(
                raw_token='token-ya-usado-006',
                correo_padre='duplicado@gmail.com',
                nombre_padre='Duplicado Intento',
                sede_id=1,
            ))
        self.assertEqual(
            str(ctx.exception),
            'Este token ya fue utilizado. Cada token es de un solo uso.',
        )

    def test_token_invalido_no_crea_cuenta_ni_vinculo(self):
        """
        Scenario 4 (refuerzo):
        Y no se crea ninguna cuenta ni vínculo cuando el token es inválido
        """
        with self.assertRaises(TokenInvalidoError):
            self.vincular_handler.handle(VincularPadreCommand(
                raw_token='token-fantasma',
                correo_padre='fantasy@gmail.com',
                nombre_padre='Fantasy User',
                sede_id=1,
            ))

        self.assertEqual(len(self.usuario_repo._store), 0)
        self.assertEqual(len(self.vinculo_repo._store), 0)


if __name__ == '__main__':
    unittest.main()
