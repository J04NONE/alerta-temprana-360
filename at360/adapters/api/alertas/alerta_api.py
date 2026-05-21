from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from at360.application.use_cases.registrar_alerta import (
    RegistrarAlertaUseCase,
    ModuloInvalidoError,
)
from at360.application.dtos.alerta_dto import AlertaDTO
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import RolUsuario


class AlertaCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        docente = resolve_domain_user(request.user)

        if docente is None or docente.rol not in (RolUsuario.DOCENTE, RolUsuario.COORDINADOR):
            return Response(
                {'detail': 'Solo docentes y coordinadores pueden registrar alertas.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        datos = request.data

        if not datos.get('modulo'):
            return Response({'detail': 'El modulo es obligatorio.'}, status=status.HTTP_400_BAD_REQUEST)
        if not datos.get('descripcion'):
            return Response({'detail': 'La descripcion es obligatoria.'}, status=status.HTTP_400_BAD_REQUEST)
        if not datos.get('estudiante_id'):
            return Response({'detail': 'El estudiante_id es obligatorio.'}, status=status.HTTP_400_BAD_REQUEST)

        dto = AlertaDTO(
            modulo=datos['modulo'],
            descripcion=datos['descripcion'],
            estudiante_id=int(datos['estudiante_id']),
        )

        try:
            use_case = RegistrarAlertaUseCase(repo=AlertaRepositorioDB())
            alerta = use_case.ejecutar(dto, docente=docente)
        except ModuloInvalidoError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                'id': alerta.id,
                'modulo': alerta.modulo,
                'nivel_riesgo': alerta.nivel_riesgo,
                'estado': alerta.estado,
                'timestamp': alerta.timestamp,
            },
            status=status.HTTP_201_CREATED,
        )
