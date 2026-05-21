from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from .serializers import RegistrarAlertaSerializer
from at360.application.use_cases.registrar_alerta import RegistrarAlertaUseCase, ModuloInvalidoError, ChecklistSEDIncompletoError
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import RolUsuario, NivelAcceso


class AlertaCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        docente = resolve_domain_user(request.user)
        if docente is None or docente.rol not in (RolUsuario.DOCENTE, RolUsuario.COORDINADOR):
            return Response(
                {'detail': 'Solo docentes y coordinadores pueden registrar alertas.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = RegistrarAlertaSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        dto = serializer.to_dto()

        try:
            alerta = RegistrarAlertaUseCase(repo=AlertaRepositorioDB()).ejecutar(dto, docente=docente)
        except (ModuloInvalidoError, ChecklistSEDIncompletoError) as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                'id': alerta.id,
                'modulo': alerta.modulo,
                'nivel_riesgo': alerta.nivel_riesgo,
                'estado': alerta.estado,
                'fecha_incidente': alerta.fecha_incidente,
                'estado_nna': alerta.estado_nna,
                'testigos_evidencias': alerta.testigos_evidencias,
                'registro_acciones': alerta.registro_acciones,
                'checklist_sed': alerta.checklist_sed,
                'timestamp': alerta.timestamp,
            },
            status=status.HTTP_201_CREATED,
        )


def _alerta_to_dict(alerta) -> dict:
    return {
        'id': alerta.id,
        'modulo': alerta.modulo,
        'nivel_riesgo': alerta.nivel_riesgo,
        'estado': alerta.estado,
        'estudiante_id': alerta.estudiante_id,
        'docente_id': alerta.docente_id,
        'fecha_incidente': alerta.fecha_incidente,
        'estado_nna': alerta.estado_nna,
        'timestamp': alerta.timestamp,
    }


class AlertaListView(APIView):
    """GET /api/v1/alertas/ — alertas activas ordenadas por criticidad (Coordinador/Rector)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = resolve_domain_user(request.user)
        if usuario is None or usuario.nivel_acceso < NivelAcceso.COORDINADOR:
            return Response(
                {'detail': 'Solo coordinadores y superiores pueden ver el listado de alertas.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        repo = AlertaRepositorioDB()
        alertas = repo.listar_activas_por_criticidad()
        return Response([_alerta_to_dict(a) for a in alertas], status=status.HTTP_200_OK)
