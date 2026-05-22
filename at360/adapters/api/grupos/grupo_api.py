from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import NivelAcceso
from at360.adapters.db.grupos.grupo_db import GrupoRepositorioDB
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.db.traspasos.traspaso_db import TraspasoRepositorioDB
from at360.application.use_cases.confirmar_grupo import (
    ListarGrupoUseCase,
    ConfirmarGrupoUseCase,
    RemoverEstudianteUseCase,
    PermisoDenegadoError,
    EstudianteConAlertaActivaError,
)


def _asignacion_to_dict(a) -> dict:
    return {
        'id':                a.id,
        'estudiante_id':     a.estudiante_id,
        'nombre_estudiante': a.nombre_estudiante,
        'confirmado_en':     a.confirmado_en,
        'vigente_hasta':     a.vigente_hasta,
        'semaforo':          a.semaforo(),
        'activo':            a.activo,
    }


class GrupoListView(APIView):
    """GET /api/v1/grupo/ — lista de estudiantes del docente con semáforo."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        docente = resolve_domain_user(request.user)
        try:
            asignaciones = ListarGrupoUseCase(GrupoRepositorioDB()).ejecutar(docente)
        except PermisoDenegadoError as e:
            return Response({'detail': str(e)}, status=status.HTTP_403_FORBIDDEN)
        return Response([_asignacion_to_dict(a) for a in asignaciones], status=status.HTTP_200_OK)


class ConfirmarGrupoView(APIView):
    """POST /api/v1/grupo/confirmar/ — confirma que la lista de estudiantes es vigente."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        docente = resolve_domain_user(request.user)
        try:
            asignaciones = ConfirmarGrupoUseCase(GrupoRepositorioDB()).ejecutar(docente)
        except PermisoDenegadoError as e:
            return Response({'detail': str(e)}, status=status.HTTP_403_FORBIDDEN)
        return Response(
            {
                'mensaje': f'Grupo confirmado. {len(asignaciones)} estudiante(s) con vigencia actualizada.',
                'grupo':   [_asignacion_to_dict(a) for a in asignaciones],
            },
            status=status.HTTP_200_OK,
        )


class RemoverEstudianteView(APIView):
    """POST /api/v1/grupo/remover/<estudiante_id>/ — remueve un estudiante del grupo."""
    permission_classes = [IsAuthenticated]

    def post(self, request, estudiante_id: int):
        docente = resolve_domain_user(request.user)
        try:
            asignacion = RemoverEstudianteUseCase(
                grupo_repo=GrupoRepositorioDB(),
                alerta_repo=AlertaRepositorioDB(),
                traspaso_repo=TraspasoRepositorioDB(),
            ).ejecutar(docente, estudiante_id)
        except PermisoDenegadoError as e:
            return Response({'detail': str(e)}, status=status.HTTP_403_FORBIDDEN)
        except EstudianteConAlertaActivaError as e:
            return Response({'detail': str(e)}, status=status.HTTP_409_CONFLICT)
        except Exception:
            return Response(
                {'detail': f'El estudiante {estudiante_id} no pertenece a tu grupo.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(_asignacion_to_dict(asignacion), status=status.HTTP_200_OK)
