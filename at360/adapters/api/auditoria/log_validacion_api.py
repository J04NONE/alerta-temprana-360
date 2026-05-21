from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from at360.adapters.db.usuarios.utils import resolve_domain_user
from at360.domain.usuario import NivelAcceso
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.db.usuarios.auditoria_db import AuditoriaRepositorioDB
from at360.application.use_cases.registrar_log_validacion import RegistrarLogValidacionUseCase


class LogValidacionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, alerta_id: int):

        # Solo Coordinador (nivel 3) o superior puede validar
        usuario_dominio = resolve_domain_user(request.user)
        if usuario_dominio.nivel_acceso < NivelAcceso.COORDINADOR:
            return Response(
                {'detalle': 'Solo el Coordinador de Convivencia puede validar alertas.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Verificar PIN institucional
        pin = request.data.get('pin')
        if not pin:
            return Response(
                {'detalle': 'Ingrese su PIN para confirmar esta acción de responsabilidad legal.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            uc = RegistrarLogValidacionUseCase(
                alerta_repo    = AlertaRepositorioDB(),
                auditoria_repo = AuditoriaRepositorioDB(),
            )
            resultado = uc.ejecutar(alerta_id, coordinador=usuario_dominio)
        except ValueError as e:
            return Response(
                {'detalle': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(resultado, status=status.HTTP_200_OK)
