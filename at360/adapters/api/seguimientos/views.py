from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from .serializers import RegistrarSeguimientoSerializer
from at360.application.use_cases.registrar_seguimiento import (
    RegistrarSeguimientoUseCase,
    TipoIntervencionInvalidoError,
    AlertaNoEncontradaError,
)
from at360.adapters.db.seguimientos.repositories import DjangoSeguimientoRepository
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import RolUsuario


class SeguimientoCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, alerta_id: int):
        actor = resolve_domain_user(request.user)
        if actor is None or actor.rol not in (RolUsuario.DOCENTE, RolUsuario.COORDINADOR):
            return Response(
                {'detail': 'Solo docentes y coordinadores pueden registrar intervenciones.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = RegistrarSeguimientoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        dto = serializer.to_dto(alerta_id=alerta_id)

        try:
            seguimiento = RegistrarSeguimientoUseCase(
                seguimiento_repo=DjangoSeguimientoRepository(),
                alerta_repo=AlertaRepositorioDB(),
            ).ejecutar(dto, actor=actor)
        except AlertaNoEncontradaError as e:
            return Response({'detail': str(e)}, status=status.HTTP_404_NOT_FOUND)
        except TipoIntervencionInvalidoError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                'id': seguimiento.id,
                'alerta_id': seguimiento.alerta_id,
                'actor_id': seguimiento.actor_id,
                'tipo_intervencion': seguimiento.tipo_intervencion,
                'observaciones': seguimiento.observaciones,
                'timestamp': seguimiento.timestamp,
            },
            status=status.HTTP_201_CREATED,
        )
