from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser

from at360.application.use_cases.cargar_datos_masivos import CargarDatosMasivos


class CargaMasivaView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes     = [MultiPartParser]

    def post(self, request):

        # Verificar que el usuario tiene nivel de acceso suficiente (nivel 4 = Admin Institución)
        if not hasattr(request.user, 'perfil') or request.user.perfil.nivel_acceso < 4:
            return Response(
                {'error': 'Solo el Administrador de Institución puede realizar cargas masivas.'},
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

        # Leer contenido del archivo
        try:
            contenido = archivo.read().decode('utf-8')
        except UnicodeDecodeError:
            return Response(
                {'error': 'El archivo debe estar codificado en UTF-8.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Ejecutar use case
        use_case  = CargarDatosMasivos()
        resultado = use_case.ejecutar(contenido)

        if not resultado['exito']:
            return Response(
                {
                    'error': 'La carga fue rechazada. Ningún registro fue importado.',
                    'errores': resultado['errores'],
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )

        return Response(resultado, status=status.HTTP_201_CREATED)
