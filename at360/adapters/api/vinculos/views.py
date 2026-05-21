import hashlib
from datetime import datetime, timedelta, timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import GenerarOTPSerializer, RegistroPadreSerializer, RevocarAccesoSerializer
from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.usuarios.repositories import (
    DjangoUsuarioRepository,
    DjangoAuditoriaRepository,
)
from at360.adapters.db.vinculos.repositories import (
    DjangoOTPTokenRepository,
    DjangoVinculoRepository,
)
from at360.application.commands.generar_otp import GenerarOTPCommand, GenerarOTPHandler
from at360.application.commands.vincular_padre import (
    VincularPadreHandler,
    TokenInvalidoError,
    TokenVencidoError,
    TokenYaUtilizadoError,
)
from at360.application.commands.revocar_acceso import (
    RevocarAccesoHandler,
    VinculoNoEncontradoError,
)
from at360.domain.usuario import RolUsuario, NivelAcceso


class GenerarOTPView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        actor = resolve_domain_user(request.user)
        if actor is None or actor.rol != RolUsuario.ADMIN_TI:
            return Response(
                {'detail': 'Solo el Administrador de TI puede generar tokens OTP.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = GenerarOTPSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        command = serializer.to_command()
        handler = GenerarOTPHandler(otp_repo=DjangoOTPTokenRepository())
        raw_token = handler.handle(command)

        valid_until = datetime.now(tz=timezone.utc) + timedelta(hours=GenerarOTPHandler.OTP_VIGENCIA_HORAS)
        return Response(
            {
                'token': raw_token,
                'estudiante_id': command.estudiante_id,
                'valid_until': valid_until.isoformat(),
            },
            status=status.HTTP_201_CREATED,
        )


class RegistroPadreView(APIView):
    permission_classes = [AllowAny]  # el OTP es la autenticación

    def post(self, request):
        serializer = RegistroPadreSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        command = serializer.to_command()
        handler = VincularPadreHandler(
            otp_repo=DjangoOTPTokenRepository(),
            usuario_repo=DjangoUsuarioRepository(),
            vinculo_repo=DjangoVinculoRepository(),
            auditoria_repo=DjangoAuditoriaRepository(),
        )

        try:
            padre, vinculo = handler.handle(command)
        except (TokenInvalidoError, TokenVencidoError, TokenYaUtilizadoError) as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        padre_orm = UsuarioORM.objects.get(pk=padre.id)
        padre_orm.set_password(serializer.validated_data['contrasena'])
        padre_orm.save(update_fields=['password'])
        refresh = RefreshToken.for_user(padre_orm)

        return Response(
            {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'padre': {
                    'id': padre.id,
                    'correo': padre.correo,
                    'rol': padre.rol,
                    'nivel_acceso': int(padre.nivel_acceso),
                    'estudiante_id': vinculo.estudiante_id,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class RevocarAccesoView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, padre_id: int):
        coordinador = resolve_domain_user(request.user)
        if coordinador is None or coordinador.nivel_acceso < NivelAcceso.COORDINADOR:
            return Response(
                {'detail': 'Solo los coordinadores pueden revocar accesos.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = RevocarAccesoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        command = serializer.to_command(
            padre_id=padre_id,
            coordinador_correo=coordinador.correo,
        )
        handler = RevocarAccesoHandler(
            vinculo_repo=DjangoVinculoRepository(),
            usuario_repo=DjangoUsuarioRepository(),
            auditoria_repo=DjangoAuditoriaRepository(),
        )

        try:
            vinculo = handler.handle(command)
        except VinculoNoEncontradoError as e:
            return Response({'detail': str(e)}, status=status.HTTP_404_NOT_FOUND)

        return Response(
            {
                'padre_id': vinculo.padre_id,
                'estudiante_id': vinculo.estudiante_id,
                'activo': vinculo.activo,
                'mensaje': 'Acceso revocado correctamente.',
            },
            status=status.HTTP_200_OK,
        )
