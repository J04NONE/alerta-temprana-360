from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import NivelAcceso
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.db.usuarios.repositories import DjangoAuditoriaRepository
from at360.application.use_cases.registrar_log_validacion import RegistrarLogValidacionUseCase


class LogValidacionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, alerta_id: int):

        # Bug 1 fix: verificar que el usuario se resolvió correctamente
        usuario_dominio = resolve_domain_user(request.user)
        if usuario_dominio is None or usuario_dominio.nivel_acceso < NivelAcceso.COORDINADOR:
            return Response(
                {'detail': 'Solo el Coordinador de Convivencia puede validar alertas.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Bug 2 fix: el PIN se pasa al use case para verificación real
        pin = request.data.get('pin')
        if not pin:
            return Response(
                {'detail': 'Ingrese su PIN para confirmar esta accion de responsabilidad legal.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            uc = RegistrarLogValidacionUseCase(
                alerta_repo    = AlertaRepositorioDB(),
                auditoria_repo = DjangoAuditoriaRepository(),
            )
            # Bug 2 fix: pasar pin al use case
            resultado = uc.ejecutar(alerta_id, coordinador=usuario_dominio, pin=pin)

        # Bug 3 fix: capturar DoesNotExist además de ValueError
        except (ValueError, Exception) as e:
            if 'DoesNotExist' in type(e).__name__:
                return Response(
                    {'detail': 'Alerta no encontrada.'},
                    status=status.HTTP_404_NOT_FOUND,
                )
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(resultado, status=status.HTTP_200_OK)
