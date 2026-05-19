from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from .serializers import RegistrarDocenteSerializer, DocenteListSerializer
from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.application.use_cases.registrar_docente import (
    RegistrarDocenteUseCase,
    CorreoYaRegistradoError,
)
from at360.adapters.db.usuarios.repositories import (
    DjangoUsuarioRepository,
    DjangoAuditoriaRepository,
)
from at360.adapters.db.usuarios.models import UsuarioORM
from at360.domain.usuario import RolUsuario


class RegistrarDocenteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        actor = resolve_domain_user(request.user)

        if actor is None or actor.rol != RolUsuario.ADMIN_TI:
            return Response(
                {'detail': 'Solo el Administrador de TI puede registrar docentes.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = RegistrarDocenteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        dto = serializer.to_dto()
        use_case = RegistrarDocenteUseCase(
            usuario_repo=DjangoUsuarioRepository(),
            auditoria_repo=DjangoAuditoriaRepository(),
        )

        try:
            usuario = use_case.execute(dto, actor_correo=actor.correo)
        except CorreoYaRegistradoError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                'id': usuario.id,
                'correo': usuario.correo,
                'rol': usuario.rol,
                'nivel_acceso': int(usuario.nivel_acceso),
            },
            status=status.HTTP_201_CREATED,
        )


class DocenteListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        actores = UsuarioORM.objects.filter(rol='Docente').order_by('first_name')
        serializer = DocenteListSerializer(actores, many=True)
        return Response(serializer.data)
