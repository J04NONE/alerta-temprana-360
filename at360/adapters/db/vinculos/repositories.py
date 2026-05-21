from datetime import datetime, timezone

from at360.domain.vinculo import TokenOTP, VinculoPadreEstudiante
from at360.ports.repositories import IOTPTokenRepository, IVinculoRepository
from .models import OTPTokenORM, VinculoPadreEstudianteORM


class DjangoOTPTokenRepository(IOTPTokenRepository):

    def guardar(self, token: TokenOTP) -> TokenOTP:
        orm = OTPTokenORM.objects.create(
            token_hash=token.token_hash,
            estudiante_id=token.estudiante_id,
            valid_until=token.valid_until,
            usado=token.usado,
        )
        return self._to_domain(orm)

    def buscar_por_hash(self, token_hash: str) -> TokenOTP | None:
        try:
            return self._to_domain(OTPTokenORM.objects.get(token_hash=token_hash))
        except OTPTokenORM.DoesNotExist:
            return None

    def marcar_usado(self, token_id: int) -> TokenOTP:
        OTPTokenORM.objects.filter(pk=token_id).update(usado=True)
        return self._to_domain(OTPTokenORM.objects.get(pk=token_id))

    @staticmethod
    def _to_domain(orm: OTPTokenORM) -> TokenOTP:
        return TokenOTP(
            id=orm.pk,
            token_hash=orm.token_hash,
            estudiante_id=orm.estudiante_id,
            valid_until=orm.valid_until,
            usado=orm.usado,
        )


class DjangoVinculoRepository(IVinculoRepository):

    def guardar(self, vinculo: VinculoPadreEstudiante) -> VinculoPadreEstudiante:
        orm = VinculoPadreEstudianteORM.objects.create(
            padre_id=vinculo.padre_id,
            estudiante_id=vinculo.estudiante_id,
            vinculado_en=vinculo.vinculado_en,
        )
        return self._to_domain(orm)

    def buscar_activo_por_padre(self, padre_id: int) -> VinculoPadreEstudiante | None:
        try:
            orm = VinculoPadreEstudianteORM.objects.get(padre_id=padre_id, activo=True)
            return self._to_domain(orm)
        except VinculoPadreEstudianteORM.DoesNotExist:
            return None

    def revocar_padre(self, padre_id: int, razon: str) -> VinculoPadreEstudiante:
        ahora = datetime.now(tz=timezone.utc)
        VinculoPadreEstudianteORM.objects.filter(padre_id=padre_id, activo=True).update(
            activo=False,
            revocado_en=ahora,
            razon_revocacion=razon,
        )
        orm = (VinculoPadreEstudianteORM.objects
               .filter(padre_id=padre_id, activo=False)
               .order_by('-revocado_en')
               .first())
        return self._to_domain(orm)

    @staticmethod
    def _to_domain(orm: VinculoPadreEstudianteORM) -> VinculoPadreEstudiante:
        return VinculoPadreEstudiante(
            id=orm.pk,
            padre_id=orm.padre_id,
            estudiante_id=orm.estudiante_id,
            vinculado_en=orm.vinculado_en,
            activo=orm.activo,
        )
