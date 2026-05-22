from datetime import datetime, timezone, timedelta
from collections import OrderedDict

from django.db.models import Count
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from at360.adapters.api.auth.resolvers import resolve_domain_user
from at360.domain.usuario import RolUsuario
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.grupos.models import GrupoAsignacionORM
from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM
from at360.adapters.db.traspasos.models import TraspasoResponsabilidadORM


MODULO_LABELS = OrderedDict([
    ('MOD-01', 'Salud y bienestar'),
    ('MOD-02', 'Seguridad física'),
    ('MOD-03', 'Convivencia escolar'),
    ('MOD-04', 'Rendimiento académico'),
    ('MOD-05', 'Asistencia y permanencia'),
    ('MOD-06', 'Necesidades educativas'),
])

RIESGO_ORDER = {'critico': 0, 'alto': 1, 'medio': 2}


def _riesgo_sort_key(a):
    return RIESGO_ORDER.get(a.get('nivel_riesgo', ''), 99)


def _build_nombre_map(ids):
    return {
        u.id: (u.get_full_name() or u.username)
        for u in UsuarioORM.objects.filter(id__in=ids)
    }


class DocenteDashboardApiView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        actor = resolve_domain_user(request.user)
        if actor is None:
            return Response({'detail': 'No autenticado.'}, status=status.HTTP_401_UNAUTHORIZED)

        if actor.rol != RolUsuario.DOCENTE:
            return Response(
                {'detail': 'Solo docentes pueden acceder a este dashboard.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        docente_id = actor.id

        # --- Stats ---
        asignaciones = GrupoAsignacionORM.objects.filter(
            activo=True, docente_id=docente_id
        )
        estudiantes_ids = list(asignaciones.values_list('estudiante_id', flat=True))
        total_estudiantes = len(set(estudiantes_ids))

        alertas_qs = AlertaORM.objects.filter(
            estudiante_id__in=estudiantes_ids, docente_id=docente_id
        )
        alertas_activas = alertas_qs.filter(estado__in=['activa', 'en_seguimiento'])
        activas_count = alertas_activas.count()
        criticas_count = alertas_activas.filter(nivel_riesgo='critico').count()

        ahora = datetime.now(tz=timezone.utc)
        pendientes_confirmacion = asignaciones.filter(
            confirmado_en__isnull=True
        ).count()

        # --- Semáforo ---
        todas_asignaciones = GrupoAsignacionORM.objects.filter(
            activo=True, docente_id=docente_id
        )
        verde = 0; amarillo = 0; rojo = 0
        for g in todas_asignaciones:
            if g.novedad_pendiente:
                amarillo += 1
            elif g.confirmado_en and g.vigente_hasta and g.vigente_hasta < ahora:
                rojo += 1
            else:
                verde += 1

        # --- Alertas recientes ---
        recientes_qs = alertas_activas.order_by('-timestamp')[:10]
        recientes_ids = set(
            list(recientes_qs.values_list('estudiante_id', flat=True)) +
            list(recientes_qs.values_list('docente_id', flat=True))
        )
        nombres_map = _build_nombre_map(recientes_ids)

        alertas_recientes = []
        for a in recientes_qs:
            alertas_recientes.append({
                'id': a.id,
                'estudiante_id': a.estudiante_id,
                'nombre_estudiante': nombres_map.get(a.estudiante_id, f'#{a.estudiante_id}'),
                'modulo': a.modulo,
                'modulo_label': MODULO_LABELS.get(a.modulo, a.modulo),
                'nivel_riesgo': a.nivel_riesgo,
                'estado': a.estado,
                'timestamp': a.timestamp,
            })
        alertas_recientes.sort(key=_riesgo_sort_key)

        # --- Alertas críticas ---
        criticas_qs = alertas_activas.filter(nivel_riesgo='critico').order_by('-timestamp')[:5]
        criticas_ids = set(
            list(criticas_qs.values_list('estudiante_id', flat=True)) +
            list(criticas_qs.values_list('docente_id', flat=True))
        )
        criticas_nombres = _build_nombre_map(criticas_ids)

        alertas_criticas = []
        for a in criticas_qs:
            alertas_criticas.append({
                'id': a.id,
                'estudiante_id': a.estudiante_id,
                'nombre_estudiante': criticas_nombres.get(a.estudiante_id, f'#{a.estudiante_id}'),
                'modulo': a.modulo,
                'modulo_label': MODULO_LABELS.get(a.modulo, a.modulo),
                'nivel_riesgo': a.nivel_riesgo,
                'estado': a.estado,
                'timestamp': a.timestamp,
            })

        return Response({
            'estadisticas': {
                'total_estudiantes': total_estudiantes,
                'pendientes_confirmacion': pendientes_confirmacion,
                'alertas_activas': activas_count,
                'criticas': criticas_count,
            },
            'semaforo': {
                'verde': verde,
                'amarillo': amarillo,
                'rojo': rojo,
            },
            'alertas_recientes': alertas_recientes,
            'alertas_criticas': alertas_criticas,
        })


class CoordinadorDashboardApiView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        actor = resolve_domain_user(request.user)
        if actor is None:
            return Response({'detail': 'No autenticado.'}, status=status.HTTP_401_UNAUTHORIZED)

        if actor.rol not in (RolUsuario.COORDINADOR, RolUsuario.RECTOR, RolUsuario.ADMIN_TI):
            return Response(
                {'detail': 'Solo coordinadores y roles superiores pueden acceder al dashboard.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        sede_id = actor.sede_id
        estudiante_ids = list(UsuarioORM.objects.filter(
            rol='Estudiante', sede_id=sede_id
        ).values_list('id', flat=True))

        if not estudiante_ids:
            return Response({
                'estadisticas': {'total_estudiantes': 0, 'alertas_activas': 0, 'criticas': 0, 'escaladas_recientes': 0},
                'alertas_por_modulo': {},
                'alertas_recientes': [],
                'casos_escalados': [],
                'pendientes_revision': [],
                'revocaciones_recientes': [],
            })

        asignaciones = GrupoAsignacionORM.objects.filter(
            activo=True, estudiante_id__in=estudiante_ids
        )
        asignados_ids = set(asignaciones.values_list('estudiante_id', flat=True))
        total_estudiantes = len(asignados_ids)

        alertas_qs = AlertaORM.objects.filter(
            estudiante_id__in=estudiante_ids
        )
        alertas_activas = alertas_qs.filter(
            estado__in=['activa', 'en_seguimiento']
        )
        activas_count = alertas_activas.count()
        criticas_count = alertas_activas.filter(nivel_riesgo='critico').count()

        # Alertas por módulo (activas + en_seguimiento)
        alertas_por_modulo = dict(
            alertas_activas.values('modulo').annotate(
                total=Count('id')
            ).values_list('modulo', 'total')
        )

        # Alertas recientes (últimas 10 activas)
        recientes_qs = alertas_activas.order_by('-timestamp')[:10]
        recientes_ids = [a.estudiante_id for a in recientes_qs] + [a.docente_id for a in recientes_qs]
        nombres_map = _build_nombre_map(set(recientes_ids))

        alertas_recientes = []
        for a in recientes_qs:
            alertas_recientes.append({
                'id': a.id,
                'estudiante_id': a.estudiante_id,
                'nombre_estudiante': nombres_map.get(a.estudiante_id, f'#{a.estudiante_id}'),
                'modulo': a.modulo,
                'modulo_label': MODULO_LABELS.get(a.modulo, a.modulo),
                'nivel_riesgo': a.nivel_riesgo,
                'estado': a.estado,
                'docente': nombres_map.get(a.docente_id, ''),
                'timestamp': a.timestamp,
            })
        alertas_recientes.sort(key=_riesgo_sort_key)

        # Casos escalados (desde LogAuditoriaORM)
        hace_72h = datetime.now(tz=timezone.utc) - timedelta(hours=72)
        escalados_logs = LogAuditoriaORM.objects.filter(
            evento='ALERTA_ESCALADA',
            timestamp__gte=hace_72h,
        ).order_by('-timestamp')[:20]

        escalados_alerta_ids = [e.detalle.get('alerta_id') for e in escalados_logs if e.detalle.get('alerta_id')]
        escalados_map = {
            a.id: {'estudiante_id': a.estudiante_id, 'nivel_riesgo': a.nivel_riesgo, 'docente_id': a.docente_id}
            for a in AlertaORM.objects.filter(id__in=escalados_alerta_ids)
        }

        casos_escalados = []
        escala_ids = set()
        for log in escalados_logs:
            aid = log.detalle.get('alerta_id')
            if not aid or aid in escala_ids:
                continue
            escala_ids.add(aid)
            info = escalados_map.get(aid, {})
            casos_escalados.append({
                'alerta_id': aid,
                'estudiante_id': info.get('estudiante_id') or log.detalle.get('estudiante_id'),
                'nivel_riesgo': info.get('nivel_riesgo') or log.detalle.get('nivel_riesgo', 'medio'),
                'escalado_en': log.timestamp,
                'nombre_estudiante': nombres_map.get(
                    info.get('estudiante_id') or log.detalle.get('estudiante_id'), ''
                ),
            })
        casos_escalados.sort(key=_riesgo_sort_key)

        # Pendientes de revision (activas + en_seguimiento sin remitir)
        pendientes_qs = alertas_activas.order_by('-timestamp')[:10]
        pendientes = []
        for a in pendientes_qs:
            pendientes.append({
                'id': a.id,
                'estudiante_id': a.estudiante_id,
                'nombre_estudiante': nombres_map.get(a.estudiante_id, f'#{a.estudiante_id}'),
                'modulo': a.modulo,
                'modulo_label': MODULO_LABELS.get(a.modulo, a.modulo),
                'nivel_riesgo': a.nivel_riesgo,
                'estado': a.estado,
                'docente': nombres_map.get(a.docente_id, ''),
                'creado_en': a.timestamp,
            })

        # Revocaciones recientes
        revocaciones_qs = VinculoPadreEstudianteORM.objects.filter(
            activo=False, revocado_en__isnull=False
        ).order_by('-revocado_en')[:10]

        revocacion_padre_ids = set(revocaciones_qs.values_list('padre_id', flat=True))
        revocacion_est_ids = set(revocaciones_qs.values_list('estudiante_id', flat=True))
        padres_map = _build_nombre_map(set(revocacion_padre_ids))
        ests_map = _build_nombre_map(set(revocacion_est_ids))

        revocaciones_recientes = []
        for r in revocaciones_qs:
            revocaciones_recientes.append({
                'padre_id': r.padre_id,
                'padre_nombre': padres_map.get(r.padre_id, f'#{r.padre_id}'),
                'estudiante_id': r.estudiante_id,
                'estudiante_nombre': ests_map.get(r.estudiante_id, f'#{r.estudiante_id}'),
                'razon': r.razon_revocacion or '',
                'revocado_en': r.revocado_en,
            })

        # Escaladas recientes count (últimas 24h)
        hace_24h = datetime.now(tz=timezone.utc) - timedelta(hours=24)
        escaladas_recientes_count = LogAuditoriaORM.objects.filter(
            evento='ALERTA_ESCALADA',
            timestamp__gte=hace_24h,
        ).count()

        return Response({
            'estadisticas': {
                'total_estudiantes': total_estudiantes,
                'alertas_activas': activas_count,
                'criticas': criticas_count,
                'escaladas_recientes': escaladas_recientes_count,
            },
            'alertas_por_modulo': alertas_por_modulo,
            'alertas_recientes': alertas_recientes,
            'casos_escalados': casos_escalados,
            'pendientes_revision': pendientes,
            'revocaciones_recientes': revocaciones_recientes,
        })
