from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from .serializers import NotificacionSerializer
from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.adapters.db.notificaciones.notificaciones_db import NotificacionRepositorioDB
from at360.domain.usuario import NivelAcceso


class NotificacionListApiView(APIView):
    """GET /api/v1/notificaciones/ — lista notificaciones del actor autenticado.
    Query params: ?solo_no_leidas=true&tipo=nueva_alerta
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = resolve_domain_user(request.user)
        if usuario is None or usuario.nivel_acceso < NivelAcceso.DOCENTE:
            return Response(
                {'detail': 'Sin permisos para consultar notificaciones.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        repo = NotificacionRepositorioDB()
        solo_no_leidas = request.query_params.get('solo_no_leidas', '').lower() == 'true'
        tipo = request.query_params.get('tipo', None)

        notificaciones = repo.listar_por_actor(
            actor_id=usuario.id,
            solo_no_leidas=solo_no_leidas,
            tipo=tipo,
            limite=100,
        )
        no_leidas = repo.contar_no_leidas(usuario.id)

        serializer = NotificacionSerializer(notificaciones, many=True)
        return Response({
            'notificaciones': serializer.data,
            'no_leidas': no_leidas,
        })


class NotificacionLeerApiView(APIView):
    """POST /api/v1/notificaciones/{pk}/leer/ — marca una notificación como leída."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk: int):
        usuario = resolve_domain_user(request.user)
        if usuario is None or usuario.nivel_acceso < NivelAcceso.DOCENTE:
            return Response(
                {'detail': 'Sin permisos.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        repo = NotificacionRepositorioDB()
        try:
            repo.marcar_como_leida(pk)
        except Exception:
            return Response(
                {'detail': 'Notificación no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        no_leidas = repo.contar_no_leidas(usuario.id)
        return Response({'ok': True, 'no_leidas': no_leidas})


class NotificacionMarcarTodasLeidasApiView(APIView):
    """POST /api/v1/notificaciones/marcar-todas-leidas/ — marca todas como leídas."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        usuario = resolve_domain_user(request.user)
        if usuario is None or usuario.nivel_acceso < NivelAcceso.DOCENTE:
            return Response(
                {'detail': 'Sin permisos.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        repo = NotificacionRepositorioDB()
        actualizadas = repo.marcar_todas_como_leidas(usuario.id)
        return Response({'ok': True, 'actualizadas': actualizadas})
