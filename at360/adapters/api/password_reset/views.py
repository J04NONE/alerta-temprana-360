from django.core.mail import send_mail
from django.conf import settings

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from .serializers import SolicitarResetSerializer, RestablecerSerializer
from at360.adapters.db.usuarios.repositories import (
    DjangoUsuarioRepository,
    DjangoOpcTokenResetRepository,
)
from at360.application.commands.recuperar_contrasena import (
    SolicitarResetHandler,
    RestablecerHandler,
    CorreoNoRegistradoError,
    TokenResetInvalidoError,
    TokenResetVencidoError,
    TokenResetYaUsadoError,
)


class SolicitarResetView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SolicitarResetSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        command = serializer.to_command()
        handler = SolicitarResetHandler(
            usuario_repo=DjangoUsuarioRepository(),
            token_repo=DjangoOpcTokenResetRepository(),
        )

        try:
            raw_token = handler.handle(command)
            self._enviar_correo(command.correo, raw_token)
        except CorreoNoRegistradoError:
            pass

        return Response(
            {'detail': 'Si el correo está registrado, recibirá un enlace de recuperación.'},
            status=status.HTTP_200_OK,
        )

    def _enviar_correo(self, correo: str, raw_token: str) -> None:
        reset_url = f'{settings.FRONTEND_URL or ""}/auth/password-reset/confirm/?token={raw_token}&correo={correo}'
        try:
            send_mail(
                subject='Recuperación de contraseña - Alerta Temprana 360',
                message=(
                    f'Ha solicitado recuperar su contraseña.\n\n'
                    f'Su token de recuperación es: {raw_token}\n\n'
                    f'Ingrese este token en el formulario de recuperación junto con su nueva contraseña.\n\n'
                    f'Si no solicitó este cambio, ignore este mensaje.'
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[correo],
                fail_silently=True,
            )
        except Exception:
            pass


class RestablecerView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RestablecerSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        command = serializer.to_command()
        handler = RestablecerHandler(
            usuario_repo=DjangoUsuarioRepository(),
            token_repo=DjangoOpcTokenResetRepository(),
        )

        try:
            handler.handle(command)
        except (
            TokenResetInvalidoError,
            TokenResetVencidoError,
            TokenResetYaUsadoError,
        ) as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {'detail': 'Contraseña actualizada correctamente. Ya puede iniciar sesión.'},
            status=status.HTTP_200_OK,
        )
