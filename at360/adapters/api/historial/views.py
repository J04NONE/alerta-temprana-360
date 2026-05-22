from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import RolUsuario
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.seguimientos.models import SeguimientoORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM
from at360.adapters.db.usuarios.repositories import DjangoAuditoriaRepository
from .serializers import AlertaHistorialCompletoSerializer, AlertaHistorialRestringidoSerializer


def _build_seguimientos_map(alerta_ids: list[int]) -> dict[int, list]:
    if not alerta_ids:
        return {}
    qs = SeguimientoORM.objects.filter(alerta_id__in=alerta_ids).order_by('timestamp')
    result: dict[int, list] = {}
    for s in qs:
        result.setdefault(s.alerta_id, []).append(s)
    return result


class HistorialEstudianteView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, estudiante_id: int):
        actor = resolve_domain_user(request.user)
        if actor is None:
            return Response({'detail': 'No autenticado.'}, status=status.HTTP_403_FORBIDDEN)

        if actor.rol == RolUsuario.PADRE:
            if not VinculoPadreEstudianteORM.objects.filter(
                padre_id=actor.id, estudiante_id=estudiante_id, activo=True
            ).exists():
                return Response(
                    {'detail': 'No tiene vínculo activo con este estudiante.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
            alertas_qs = AlertaORM.objects.filter(
                estudiante_id=estudiante_id,
            ).exclude(estado='cerrada').order_by('-timestamp')
            data = AlertaHistorialRestringidoSerializer(alertas_qs, many=True).data

        elif actor.rol == RolUsuario.DOCENTE:
            from at360.adapters.db.grupos.grupo_db import GrupoRepositorioDB
            tiene_acceso = GrupoRepositorioDB().tiene_confirmacion_vigente(actor.id)

            alertas_qs = AlertaORM.objects.filter(
                estudiante_id=estudiante_id,
                docente_id=actor.id,
            ).order_by('-timestamp')

            if tiene_acceso:
                alerta_ids = list(alertas_qs.values_list('id', flat=True))
                seguimientos_map = _build_seguimientos_map(alerta_ids)
                data = AlertaHistorialCompletoSerializer(
                    alertas_qs, many=True, context={'seguimientos_map': seguimientos_map}
                ).data
            else:
                data = AlertaHistorialRestringidoSerializer(alertas_qs, many=True).data

        elif actor.rol in (RolUsuario.COORDINADOR, RolUsuario.RECTOR, RolUsuario.ADMIN_TI):
            alertas_qs = AlertaORM.objects.filter(
                estudiante_id=estudiante_id,
            ).order_by('-timestamp')
            alerta_ids = list(alertas_qs.values_list('id', flat=True))
            seguimientos_map = _build_seguimientos_map(alerta_ids)
            data = AlertaHistorialCompletoSerializer(
                alertas_qs, many=True, context={'seguimientos_map': seguimientos_map}
            ).data

        else:
            return Response(
                {'detail': 'No tiene permisos para consultar el historial.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        DjangoAuditoriaRepository().registrar(
            actor_correo=actor.correo,
            evento='HISTORIAL_CONSULTADO',
            detalle={'estudiante_id': estudiante_id, 'rol_actor': actor.rol},
        )

        return Response({'estudiante_id': estudiante_id, 'alertas': data})
