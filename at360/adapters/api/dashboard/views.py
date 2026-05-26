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
from at360.adapters.db.datos.models import DatoAcademicoORM, ImportacionLogORM
from django.db.models import Count, Q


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

        # Casos escalados (desde LogAuditoriaORM) — filtrados por sede
        hace_72h = datetime.now(tz=timezone.utc) - timedelta(hours=72)
        escalados_logs = LogAuditoriaORM.objects.filter(
            evento='ALERTA_ESCALADA',
            timestamp__gte=hace_72h,
        ).order_by('-timestamp')[:50]

        escalados_alerta_ids = [e.detalle.get('alerta_id') for e in escalados_logs if e.detalle.get('alerta_id')]
        escalados_map = {
            a.id: {'estudiante_id': a.estudiante_id, 'nivel_riesgo': a.nivel_riesgo, 'docente_id': a.docente_id}
            for a in AlertaORM.objects.filter(id__in=escalados_alerta_ids)
        }

        estudiante_ids_set = set(estudiante_ids)
        casos_escalados = []
        escala_ids = set()
        for log in escalados_logs:
            aid = log.detalle.get('alerta_id')
            if not aid or aid in escala_ids:
                continue
            info = escalados_map.get(aid, {})
            log_est_id = info.get('estudiante_id') or log.detalle.get('estudiante_id')
            if log_est_id not in estudiante_ids_set:
                continue
            escala_ids.add(aid)
            casos_escalados.append({
                'alerta_id': aid,
                'estudiante_id': log_est_id,
                'nivel_riesgo': info.get('nivel_riesgo') or log.detalle.get('nivel_riesgo', 'medio'),
                'escalado_en': log.timestamp,
                'nombre_estudiante': nombres_map.get(log_est_id, ''),
            })
        casos_escalados.sort(key=_riesgo_sort_key)

        # Pendientes de revision (alertas activas sin seguimiento registrado)
        pendientes_qs = alertas_activas.filter(estado='activa').order_by('-timestamp')[:10]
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

        # Revocaciones recientes (solo de la sede del coordinador)
        revocaciones_qs = VinculoPadreEstudianteORM.objects.filter(
            activo=False, revocado_en__isnull=False,
            estudiante_id__in=estudiante_ids,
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

        # Escaladas recientes count (últimas 24h) — filtrado por sede
        hace_24h = datetime.now(tz=timezone.utc) - timedelta(hours=24)
        escaladas_24h_logs = LogAuditoriaORM.objects.filter(
            evento='ALERTA_ESCALADA',
            timestamp__gte=hace_24h,
        )
        escaladas_24h_ids = [e.detalle.get('alerta_id') for e in escaladas_24h_logs if e.detalle.get('alerta_id')]
        escaladas_24h_alerta_ids = set(
            AlertaORM.objects.filter(
                id__in=escaladas_24h_ids,
                estudiante_id__in=estudiante_ids,
            ).values_list('id', flat=True)
        )
        escaladas_recientes_count = len(escaladas_24h_alerta_ids)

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


MODULO_ORDER = ['MOD-01', 'MOD-02', 'MOD-03', 'MOD-04', 'MOD-05', 'MOD-06']


class RectorDashboardApiView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        actor = resolve_domain_user(request.user)
        if actor is None:
            return Response({'detail': 'No autenticado.'}, status=status.HTTP_401_UNAUTHORIZED)

        if actor.rol != RolUsuario.RECTOR:
            return Response(
                {'detail': 'Solo rectores pueden acceder a este dashboard.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        sede_id = actor.sede_id
        estudiante_ids = list(UsuarioORM.objects.filter(
            rol='Estudiante', sede_id=sede_id
        ).values_list('id', flat=True))

        if not estudiante_ids:
            return Response({
                'estadisticas_globales': {'total_alertas': 0, 'activas': 0, 'en_seguimiento': 0, 'remitidas': 0, 'validadas': 0, 'cerradas': 0, 'tasa_cierre': 0.0},
                'riesgo_academico': {'total_estudiantes_con_indicador': 0, 'por_indicador': {'nota_cero': 0, 'tres_o_mas_matriculas': 0}},
                'alertas_escaladas': [],
                'carga_masiva_reciente': {'total_importaciones': 0, 'ultima_importacion': None, 'ultimo_registros': 0, 'ultimo_alertas_generadas': 0},
                'alertas_por_modulo': {},
            })

        # --- Estadisticas globales ---
        alertas_qs = AlertaORM.objects.filter(estudiante_id__in=estudiante_ids)
        total_alertas = alertas_qs.count()
        activas = alertas_qs.filter(estado='activa').count()
        en_seguimiento = alertas_qs.filter(estado='en_seguimiento').count()
        remitidas = alertas_qs.filter(estado='remitida').count()
        validadas = alertas_qs.filter(estado='validada').count()
        cerradas = alertas_qs.filter(estado='cerrada').count()
        tasa_cierre = round((cerradas / total_alertas * 100), 1) if total_alertas > 0 else 0.0

        # --- Riesgo academico (RF-03) ---
        nota_cero_ids = set(DatoAcademicoORM.objects.filter(
            estudiante_id__in=estudiante_ids, nota=0.0
        ).values_list('estudiante_id', flat=True))

        tres_matriculas_ids = set(DatoAcademicoORM.objects.filter(
            estudiante_id__in=estudiante_ids, num_matriculas__gte=3
        ).values_list('estudiante_id', flat=True))

        total_con_indicador = len(nota_cero_ids | tres_matriculas_ids)

        # --- Alertas escaladas (HU-10) ---
        hace_7d = datetime.now(tz=timezone.utc) - timedelta(days=7)
        escalados_logs = LogAuditoriaORM.objects.filter(
            evento='ALERTA_ESCALADA',
            timestamp__gte=hace_7d,
        ).order_by('-timestamp')[:50]

        escalados_alerta_ids = [
            e.detalle.get('alerta_id') for e in escalados_logs
            if e.detalle.get('alerta_id')
        ]
        alertas_map = {
            a.id: {
                'estudiante_id': a.estudiante_id,
                'nivel_riesgo': a.nivel_riesgo,
                'docente_id': a.docente_id,
                'modulo': a.modulo,
            }
            for a in AlertaORM.objects.filter(
                id__in=escalados_alerta_ids, estudiante_id__in=estudiante_ids
            )
        }

        alertas_escaladas = []
        vistos = set()
        for log in escalados_logs:
            aid = log.detalle.get('alerta_id')
            if not aid or aid in vistos or aid not in alertas_map:
                continue
            vistos.add(aid)
            info = alertas_map[aid]
            horas = (datetime.now(tz=timezone.utc) - log.timestamp).total_seconds() / 3600
            alertas_escaladas.append({
                'alerta_id': aid,
                'nivel_riesgo': info['nivel_riesgo'],
                'modulo': info['modulo'],
                'estudiante_id': info['estudiante_id'],
                'docente_id': info['docente_id'],
                'escalada_en': log.timestamp,
                'horas_sin_atencion': round(horas, 1),
            })
        alertas_escaladas.sort(key=lambda x: RIESGO_ORDER.get(x.get('nivel_riesgo', ''), 99))

        # --- Carga masiva reciente ---
        total_importaciones = ImportacionLogORM.objects.filter(tipo='carga_masiva').count()
        ultima = ImportacionLogORM.objects.filter(tipo='carga_masiva').order_by('-creado_en').first()
        carga_masiva_reciente = {
            'total_importaciones': total_importaciones,
            'ultima_importacion': ultima.creado_en.isoformat() if ultima else None,
            'ultimo_registros': ultima.resultado.get('registros', 0) if ultima and ultima.resultado else 0,
            'ultimo_alertas_generadas': ultima.resultado.get('alertas_generadas', 0) if ultima and ultima.resultado else 0,
        }

        # --- Alertas por modulo + nivel de riesgo ---
        alertas_activas_qs = alertas_qs.filter(
            estado__in=['activa', 'en_seguimiento']
        )
        modulos_raw = alertas_activas_qs.values('modulo', 'nivel_riesgo').annotate(
            count=Count('id')
        )

        alertas_por_modulo = {}
        for m in MODULO_ORDER:
            alertas_por_modulo[m] = {'critico': 0, 'alto': 0, 'medio': 0, 'total': 0}
        for entry in modulos_raw:
            m = entry['modulo']
            nr = entry['nivel_riesgo']
            c = entry['count']
            if m in alertas_por_modulo:
                alertas_por_modulo[m][nr] = c
                alertas_por_modulo[m]['total'] += c

        return Response({
            'estadisticas_globales': {
                'total_alertas': total_alertas,
                'activas': activas,
                'en_seguimiento': en_seguimiento,
                'remitidas': remitidas,
                'validadas': validadas,
                'cerradas': cerradas,
                'tasa_cierre': tasa_cierre,
            },
            'riesgo_academico': {
                'total_estudiantes_con_indicador': total_con_indicador,
                'por_indicador': {
                    'nota_cero': len(nota_cero_ids),
                    'tres_o_mas_matriculas': len(tres_matriculas_ids),
                },
            },
            'alertas_escaladas': alertas_escaladas,
            'carga_masiva_reciente': carga_masiva_reciente,
            'alertas_por_modulo': alertas_por_modulo,
        })


class AdminTIDashboardApiView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        actor = resolve_domain_user(request.user)
        if actor is None:
            return Response({'detail': 'No autenticado.'}, status=status.HTTP_401_UNAUTHORIZED)

        if actor.rol != RolUsuario.ADMIN_TI:
            return Response(
                {'detail': 'Solo administradores TI pueden acceder a este dashboard.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        ahora = datetime.now(tz=timezone.utc)

        # --- Totales globales ---
        total_usuarios = UsuarioORM.objects.count()
        por_rol = {}
        for r in ['Docente', 'Estudiante', 'Padre', 'Coordinador', 'Rector', 'AdminTI']:
            cnt = UsuarioORM.objects.filter(rol=r).count()
            if cnt > 0:
                por_rol[r] = cnt

        alertas_qs = AlertaORM.objects.all()
        alertas_total = alertas_qs.count()
        alertas_por_estado = {}
        for e in ['activa', 'en_seguimiento', 'remitida', 'validada', 'cerrada']:
            cnt = alertas_qs.filter(estado=e).count()
            if cnt > 0:
                alertas_por_estado[e] = cnt

        # --- Usuarios por sede ---
        sede_rows = (
            UsuarioORM.objects
            .exclude(sede_id__isnull=True)
            .values('sede_id', 'rol')
            .annotate(count=Count('id'))
        )
        sede_map: dict = {}
        sede_last = {}
        for row in sede_rows:
            sid = row['sede_id']
            if sid not in sede_map:
                sede_map[sid] = {'sede_id': sid}
            sede_map[sid][row['rol'].lower()] = row['count']
            if sid not in sede_last:
                sede_last[sid] = UsuarioORM.objects.filter(sede_id=sid).order_by('-last_login').values_list('last_login', flat=True).first()

        usuarios_por_sede = []
        for sid in sorted(sede_map.keys()):
            entry = sede_map[sid]
            entry['nombre'] = f"Sede #{sid}"
            entry['ultima_actividad'] = sede_last.get(sid)
            usuarios_por_sede.append(entry)

        # --- Logs de auditoría ---
        logs_qs = LogAuditoriaORM.objects.order_by('-timestamp')[:50]
        logs_auditoria = []
        for log in logs_qs:
            logs_auditoria.append({
                'id': log.id,
                'actor_correo': log.actor_correo,
                'evento': log.evento,
                'detalle': log.detalle,
                'timestamp': log.timestamp,
            })

        # --- Estado del sistema ---
        alertas_activas_global = alertas_qs.filter(estado__in=['activa', 'en_seguimiento']).count()
        hace_24h = ahora - timedelta(hours=24)
        escalamientos_24h = LogAuditoriaORM.objects.filter(
            evento='ALERTA_ESCALADA', timestamp__gte=hace_24h
        ).count()
        ultimo_escalamiento = LogAuditoriaORM.objects.filter(
            evento='ALERTA_ESCALADA'
        ).order_by('-timestamp').values_list('timestamp', flat=True).first()

        total_carga_masiva = ImportacionLogORM.objects.filter(tipo='carga_masiva').count()
        total_delta = ImportacionLogORM.objects.filter(tipo='delta_csv').count()

        estado_sistema = {
            'alertas_activas_global': alertas_activas_global,
            'escalamientos_ultimas_24h': escalamientos_24h,
            'ultimo_escalamiento': ultimo_escalamiento,
            'total_importaciones_carga_masiva': total_carga_masiva,
            'total_importaciones_delta': total_delta,
        }

        # --- Revocaciones recientes ---
        revocaciones_qs = VinculoPadreEstudianteORM.objects.filter(
            activo=False, revocado_en__isnull=False
        ).order_by('-revocado_en')[:20]

        rev_padre_ids = set(revocaciones_qs.values_list('padre_id', flat=True))
        rev_est_ids = set(revocaciones_qs.values_list('estudiante_id', flat=True))
        padres_map = _build_nombre_map(rev_padre_ids)
        ests_map = _build_nombre_map(rev_est_ids)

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

        return Response({
            'totales_globales': {
                'total_usuarios': total_usuarios,
                'por_rol': por_rol,
                'alertas_total': alertas_total,
                'alertas_por_estado': alertas_por_estado,
            },
            'usuarios_por_sede': usuarios_por_sede,
            'logs_auditoria': logs_auditoria,
            'estado_sistema': estado_sistema,
            'revocaciones_recientes': revocaciones_recientes,
        })
