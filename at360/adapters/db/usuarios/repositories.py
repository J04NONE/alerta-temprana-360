from at360.ports.repositories import IUsuarioRepository, IAuditoriaRepository
from at360.domain.usuario import Usuario, NivelAcceso
from .models import UsuarioORM, LogAuditoriaORM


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


class DjangoAuditoriaRepository(IAuditoriaRepository):

    def registrar(self, actor_correo: str, evento: str, detalle: dict) -> None:
        LogAuditoriaORM.objects.create(
            actor_correo=actor_correo,
            evento=evento,
            detalle=detalle,
        )
