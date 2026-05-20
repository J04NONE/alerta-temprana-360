from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from ...application.use_cases.registrar_alerta import RegistrarAlerta
from ...application.dtos.alerta_dto import AlertaDTO
from ...adapters.db.alerta_db import AlertaRepositorioDB
from ...domain.usuario import Usuario


class AlertaCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        datos = request.data

        # Validar que no falte ningún campo obligatorio
        if not datos.get('modulo'):
            return Response(
                {'error': 'El módulo es obligatorio.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        if not datos.get('descripcion'):
            return Response(
                {'error': 'La descripción es obligatoria.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        if not datos.get('estudiante_id'):
            return Response(
                {'error': 'El estudiante es obligatorio.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            estudiante = Usuario.objects.get(id=datos['estudiante_id'])
        except Usuario.DoesNotExist:
            return Response(
                {'error': 'Estudiante no encontrado.'},
                status=status.HTTP_404_NOT_FOUND
            )

        dto = AlertaDTO(
            modulo=datos['modulo'],
            descripcion=datos['descripcion'],
            estudiante=estudiante,
        )

        try:
            repo = AlertaRepositorioDB()
            use_case = RegistrarAlerta(repo)
            alerta = use_case.ejecutar(dto, docente=request.user)
        except PermissionError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_403_FORBIDDEN
            )

        return Response(
            {
                'id': alerta.id,
                'modulo': alerta.modulo,
                'nivel_riesgo': alerta.nivel_riesgo,
                'estado': alerta.estado,
                'timestamp': alerta.timestamp,
            },
            status=status.HTTP_201_CREATED
        )
