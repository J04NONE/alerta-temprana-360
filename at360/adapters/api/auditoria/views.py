from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from .serializers import AuditoriaLogSerializer
from at360.adapters.db.usuarios.models import LogAuditoriaORM


class AuditoriaLogListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = LogAuditoriaORM.objects.all()

        modulo = request.query_params.get('modulo')
        if modulo:
            qs = qs.filter(evento__icontains=modulo)

        qs = qs.order_by('-timestamp')[:50]
        serializer = AuditoriaLogSerializer(qs, many=True)
        return Response(serializer.data)
