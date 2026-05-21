from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated

from at360.adapters.db.usuarios.utils import resolve_domain_user
from at360.domain.usuario import NivelAcceso
from at360.adapters.db.alertas.alerta_db import AlertaRepositorioDB
from at360.adapters.db.datos.dato_academico_db import DatoAcademicoRepositorioDB
from at360.application.use_cases.cargar_datos_masivos import CargarDatosMasivosUseCase


class CargaMasivaView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes     = [MultiPartParser]

    def post(self, request):

        # Verificar nivel de acceso usando el helper del proyecto
        usuario_dominio = resolve_domain_user(request.user)
        if usuario_dominio.nivel_acceso not in (
            NivelAcceso.RECTOR,
            NivelAcceso.COORDINADOR,
        ):
            return Response(
                {'detail': 'Sin permiso.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Verificar que se subió un archivo
        archivo = request.FILES.get('archivo')
        if not archivo:
            return Response(
                {'error': 'No se encontró ningún archivo. Sube un CSV con el campo "archivo".'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Verificar extensión
        if not archivo.name.endswith('.csv'):
            return Response(
                {'error': 'El archivo debe ser formato CSV.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Leer contenido
        try:
            contenido = archivo.read().decode('utf-8')
        except UnicodeDecodeError:
            return Response(
                {'error': 'El archivo debe estar codificado en UTF-8.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Inyectar repositorios y ejecutar use case
        uc = CargarDatosMasivosUseCase(
            alerta_repo = AlertaRepositorioDB(),
            dato_repo   = DatoAcademicoRepositorioDB(),
        )
        resultado = uc.ejecutar(contenido, actor_id=request.user.id)

        if not resultado['exito']:
            return Response(
                {
                    'error': 'La carga fue rechazada. Ningún registro fue importado.',
                    'errores': resultado['errores'],
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )

        return Response(resultado, status=status.HTTP_201_CREATED)
