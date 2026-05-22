from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.adapters.db.traspasos.traspaso_db import TraspasoRepositorioDB
from at360.adapters.db.grupos.grupo_db import GrupoRepositorioDB
from at360.adapters.db.usuarios.repositories import DjangoAuditoriaRepository
from at360.application.use_cases.traspaso_responsabilidad import (
    IniciarTraspasoUseCase,
    AceptarTraspasoUseCase,
    RechazarTraspasoUseCase,
    PermisoDenegadoError,
    EstudianteNoEnGrupoError,
    TraspasoNoAceptableError,
)


def _traspaso_to_dict(t) -> dict:
    return {
        'id':                   t.id,
        'estudiante_id':        t.estudiante_id,
        'nombre_estudiante':    t.nombre_estudiante,
        'docente_origen_id':    t.docente_origen_id,
        'docente_receptor_id':  t.docente_receptor_id,
        'estado':               t.estado,
        'creado_en':            t.creado_en,
        'respondido_en':        t.respondido_en,
        'esta_expirado':        t.esta_expirado(),
    }


class IniciarTraspasoView(APIView):
    """POST /api/v1/traspasos/ — Docente inicia un traspaso de responsabilidad."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        actor = resolve_domain_user(request.user)
        estudiante_id       = request.data.get('estudiante_id')
        docente_receptor_id = request.data.get('docente_receptor_id')

        if not estudiante_id or not docente_receptor_id:
            return Response(
                {'detail': 'Se requieren estudiante_id y docente_receptor_id.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            traspaso = IniciarTraspasoUseCase(
                traspaso_repo = TraspasoRepositorioDB(),
                grupo_repo    = GrupoRepositorioDB(),
            ).ejecutar(actor, int(estudiante_id), int(docente_receptor_id))
        except PermisoDenegadoError as e:
            return Response({'detail': str(e)}, status=status.HTTP_403_FORBIDDEN)
        except EstudianteNoEnGrupoError as e:
            return Response({'detail': str(e)}, status=status.HTTP_404_NOT_FOUND)

        return Response(_traspaso_to_dict(traspaso), status=status.HTTP_201_CREATED)


class PendientesReceptorView(APIView):
    """GET /api/v1/traspasos/pendientes/ — Traspasos pendientes donde el usuario es receptor."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        actor = resolve_domain_user(request.user)
        traspasos = TraspasoRepositorioDB().listar_pendientes_por_receptor(actor.id)
        return Response([_traspaso_to_dict(t) for t in traspasos], status=status.HTTP_200_OK)


class AceptarTraspasoView(APIView):
    """POST /api/v1/traspasos/<id>/aceptar/ — Receptor acepta el traspaso."""
    permission_classes = [IsAuthenticated]

    def post(self, request, traspaso_id: int):
        receptor = resolve_domain_user(request.user)
        try:
            traspaso = AceptarTraspasoUseCase(
                traspaso_repo  = TraspasoRepositorioDB(),
                grupo_repo     = GrupoRepositorioDB(),
                auditoria_repo = DjangoAuditoriaRepository(),
            ).ejecutar(receptor, traspaso_id)
        except PermisoDenegadoError as e:
            return Response({'detail': str(e)}, status=status.HTTP_403_FORBIDDEN)
        except TraspasoNoAceptableError as e:
            return Response({'detail': str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_404_NOT_FOUND)

        return Response(_traspaso_to_dict(traspaso), status=status.HTTP_200_OK)


class RechazarTraspasoView(APIView):
    """POST /api/v1/traspasos/<id>/rechazar/ — Receptor rechaza el traspaso."""
    permission_classes = [IsAuthenticated]

    def post(self, request, traspaso_id: int):
        receptor = resolve_domain_user(request.user)
        try:
            traspaso = RechazarTraspasoUseCase(
                traspaso_repo  = TraspasoRepositorioDB(),
                auditoria_repo = DjangoAuditoriaRepository(),
            ).ejecutar(receptor, traspaso_id)
        except PermisoDenegadoError as e:
            return Response({'detail': str(e)}, status=status.HTTP_403_FORBIDDEN)
        except TraspasoNoAceptableError as e:
            return Response({'detail': str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_404_NOT_FOUND)

        return Response(_traspaso_to_dict(traspaso), status=status.HTTP_200_OK)


class EnviadosView(APIView):
    """GET /api/v1/traspasos/enviados/ — Traspasos donde el usuario es docente origen."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        actor = resolve_domain_user(request.user)
        traspasos = TraspasoRepositorioDB().listar_por_docente_origen(actor.id)
        return Response([_traspaso_to_dict(t) for t in traspasos], status=status.HTTP_200_OK)
