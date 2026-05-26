from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated

from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import NivelAcceso
from at360.adapters.db.grupos.grupo_db import GrupoRepositorioDB
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.db.usuarios.repositories import DjangoAuditoriaRepository
from at360.application.use_cases.cargar_delta_csv import CargarDeltaCSVUseCase
from at360.adapters.db.datos.importacion_log_db import ImportacionLogRepositorioDB


class DeltaCSVView(APIView):
    """POST /api/v1/datos/delta/ — Carga incremental de novedades de matrícula."""
    permission_classes = [IsAuthenticated]
    parser_classes     = [MultiPartParser]

    def post(self, request):
        usuario = resolve_domain_user(request.user)
        if usuario.nivel_acceso != NivelAcceso.ADMIN_TI:
            return Response(
                {'detalle': 'No tienes permiso para cargar novedades de matrícula.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        archivo = request.FILES.get('archivo')
        if not archivo:
            return Response(
                {'detalle': 'No se encontró ningún archivo. Envía un CSV en el campo "archivo".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not archivo.name.endswith('.csv'):
            return Response(
                {'detalle': 'El archivo debe tener formato CSV.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            contenido = archivo.read().decode('utf-8')
        except UnicodeDecodeError:
            return Response(
                {'detalle': 'El archivo debe estar codificado en UTF-8.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        resultado = CargarDeltaCSVUseCase(
            grupo_repo     = GrupoRepositorioDB(),
            alerta_repo    = AlertaRepositorioDB(),
            auditoria_repo = DjangoAuditoriaRepository(),
        ).ejecutar(contenido, actor_id=request.user.id)

        if not resultado['exito']:
            return Response(
                {
                    'detalle': 'El Delta-CSV fue rechazado. Ningún cambio fue aplicado.',
                    'errores': resultado['errores'],
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        ImportacionLogRepositorioDB().guardar(
            tipo='delta_csv',
            archivo=archivo.name,
            actor_id=request.user.id,
            resultado=resultado,
            estado='exitoso',
        )

        return Response(resultado, status=status.HTTP_200_OK)
