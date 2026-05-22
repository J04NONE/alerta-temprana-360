from datetime import datetime, timezone

from at360.ports.repositories import IUsuarioRepository, IAuditoriaRepository, IOpcTokenResetRepository
from at360.domain.usuario import Usuario, NivelAcceso
from at360.domain.recuperar_contrasena import TokenReset
from .models import UsuarioORM, LogAuditoriaORM, OpcTokenResetORM


class DjangoUsuarioRepository(IUsuarioRepository):

    def guardar(self, usuario: Usuario) -> Usuario:
        orm = UsuarioORM(
            email=usuario.correo,
            username=usuario.correo,        # AbstractUser requiere username
            first_name=usuario.nombre_completo,
            rol=usuario.rol,
            sede_id=usuario.sede_id,
            nivel_acceso=int(usuario.nivel_acceso),
        )
        orm.set_unusable_password()         # cuentas creadas por admin usan OTP/invitación
        orm.save()
        return self._to_domain(orm)

    def existe_por_correo(self, correo: str) -> bool:
        return UsuarioORM.objects.filter(email=correo).exists()

    def desactivar(self, usuario_id: int) -> None:
        UsuarioORM.objects.filter(pk=usuario_id).update(is_active=False)

    def actualizar_contrasena(self, correo: str, nueva_contrasena: str) -> None:
        usuario = UsuarioORM.objects.get(email=correo)
        usuario.set_password(nueva_contrasena)
        usuario.save(update_fields=['password'])

    @staticmethod
    def _to_domain(orm: UsuarioORM) -> Usuario:
        return Usuario(
            id=orm.pk,
            correo=orm.email,
            nombre_completo=orm.first_name,
            rol=orm.rol,
            sede_id=orm.sede_id,
            nivel_acceso=NivelAcceso(orm.nivel_acceso),
        )


class DjangoOpcTokenResetRepository(IOpcTokenResetRepository):

    def guardar(self, token: TokenReset) -> TokenReset:
        orm = OpcTokenResetORM.objects.create(
            correo=token.correo,
            token_hash=token.token_hash,
            expira_en=token.expira_en,
            usado=token.usado,
        )
        return self._to_domain(orm)

    def buscar_por_hash(self, token_hash: str) -> TokenReset | None:
        try:
            return self._to_domain(OpcTokenResetORM.objects.get(token_hash=token_hash))
        except OpcTokenResetORM.DoesNotExist:
            return None

    def buscar_activo_por_correo(self, correo: str) -> list[TokenReset]:
        orms = OpcTokenResetORM.objects.filter(
            correo=correo, usado=False,
            expira_en__gt=datetime.now(tz=timezone.utc),
        )
        return [self._to_domain(o) for o in orms]

    def marcar_usado(self, token_id: int) -> TokenReset:
        OpcTokenResetORM.objects.filter(pk=token_id).update(usado=True)
        return self._to_domain(OpcTokenResetORM.objects.get(pk=token_id))

    def invalidar_tokens_anteriores(self, correo: str) -> None:
        OpcTokenResetORM.objects.filter(correo=correo, usado=False).update(usado=True)

    @staticmethod
    def _to_domain(orm: OpcTokenResetORM) -> TokenReset:
        return TokenReset(
            id=orm.pk,
            correo=orm.correo,
            token_hash=orm.token_hash,
            creado_en=orm.creado_en,
            expira_en=orm.expira_en,
            usado=orm.usado,
        )


class DjangoAuditoriaRepository(IAuditoriaRepository):

    def registrar(self, actor_correo: str, evento: str, detalle: dict) -> None:
        LogAuditoriaORM.objects.create(
            actor_correo=actor_correo,
            evento=evento,
            detalle=detalle,
        )
