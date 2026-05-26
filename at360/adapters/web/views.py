import json
from datetime import datetime, timezone, timedelta
from django.http import Http404, JsonResponse, HttpResponse
from django.views.generic import TemplateView
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.seguimientos.models import SeguimientoORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM
from at360.adapters.db.grupos.models import GrupoAsignacionORM
from at360.adapters.db.datos.models import DatoAcademicoORM
from at360.adapters.db.datos.importacion_log_db import ImportacionLogRepositorioDB


class LoginView(TemplateView):
    template_name = 'registration/login.html'

    def post(self, request, *args, **kwargs):
        from django.contrib.auth import authenticate, login as auth_login
        from django.shortcuts import render, redirect
        from rest_framework_simplejwt.tokens import RefreshToken

        username = request.POST.get('username') or request.POST.get('email')
        password = request.POST.get('password')

        if username and password:
            user = authenticate(request, email=username, password=password)
            if user is not None:
                auth_login(request, user)
                from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
                refresh = RefreshToken.for_user(user)
                refresh['email'] = user.email
                refresh['nivel_acceso'] = user.nivel_acceso
                refresh['rol'] = user.rol
                refresh['sede_id'] = user.sede_id
                refresh['nombre_completo'] = user.first_name or user.email.split('@')[0]
                access = AccessToken()
                access['user_id'] = user.pk
                access['email'] = user.email
                access['nivel_acceso'] = user.nivel_acceso
                access['rol'] = user.rol
                access['sede_id'] = user.sede_id
                access['nombre_completo'] = user.first_name or user.email.split('@')[0]
                nivel = user.nivel_acceso or 0
                rol = user.rol or ''
                if rol == 'AdminTI' or nivel >= 5:
                    dashboard_url = '/dashboard/admin/'
                elif rol == 'Rector' or nivel >= 4:
                    dashboard_url = '/dashboard/rector/'
                elif rol == 'Coordinador' or nivel >= 3:
                    dashboard_url = '/dashboard/coordinador/'
                else:
                    dashboard_url = '/dashboard/docente/'
                return render(request, 'registration/login_redirect.html', {
                    'access_token': str(access),
                    'refresh_token': str(refresh),
                    'dashboard_url': dashboard_url,
                })

        context = self.get_context_data(**kwargs)
        context['error'] = 'Credenciales inválidas. Verifique su correo y contraseña.'
        return self.render_to_response(context)


class LogoutView(TemplateView):
    def get(self, request, *args, **kwargs):
        from django.contrib.auth import logout as django_logout
        from django.shortcuts import redirect
        django_logout(request)
        return redirect('login')

    def post(self, request, *args, **kwargs):
        from django.http import JsonResponse
        from django.contrib.auth import logout as django_logout
        django_logout(request)
        return JsonResponse({'ok': True, 'detail': 'Sesion cerrada.'})


class NotFoundView(TemplateView):
    template_name = '404.html'


class TeacherManagementView(TemplateView):
    template_name = 'dashboard/teacher_management.html'


class GenerateOTPView(TemplateView):
    template_name = 'auth/generate_otp.html'


class ParentRegistrationView(TemplateView):
    template_name = 'auth/parent_registration.html'


class AlertRegistrationView(TemplateView):
    template_name = 'dashboard/alert_registration.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        estudiantes = UsuarioORM.objects.filter(rol='Estudiante').order_by('id').values(
            'id', 'first_name', 'last_name', 'email', 'sede_id'
        )
        context['estudiantes'] = list(estudiantes)
        preselected = self.request.GET.get('estudiante_id')
        context['estudiante_id'] = int(preselected) if preselected and preselected.isdigit() else None
        return context


class StudentHistory360View(TemplateView):
    template_name = 'dashboard/student_history_360.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        student_id = kwargs.get('student_id')
        context['student_id'] = student_id

        estudiante = UsuarioORM.objects.filter(id=student_id).values(
            'id', 'first_name', 'last_name', 'email', 'sede_id'
        ).first()
        profile = {
            'id': student_id,
            'full_name': f"Estudiante #{student_id}",
            'email': '',
            'sede_id': None,
            'guardian_name': '',
            'guardian_email': '',
        }
        if estudiante:
            profile.update({
                'id': estudiante['id'],
                'full_name': (f"{estudiante.get('first_name') or ''} {estudiante.get('last_name') or ''}").strip() or f"Estudiante #{student_id}",
                'email': estudiante.get('email') or '',
                'sede_id': estudiante.get('sede_id'),
            })

        vinculo = VinculoPadreEstudianteORM.objects.filter(
            estudiante_id=student_id, activo=True
        ).order_by('-vinculado_en').first()
        if vinculo:
            padre = UsuarioORM.objects.filter(id=vinculo.padre_id).values(
                'first_name', 'last_name', 'email'
            ).first()
            if padre:
                profile['guardian_name'] = (f"{padre.get('first_name') or ''} {padre.get('last_name') or ''}").strip()
                profile['guardian_email'] = padre.get('email') or ''

        context['student_profile'] = profile
        return context


class AlertFollowUpView(TemplateView):
    template_name = 'dashboard/alert_followup.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        alerta_id = kwargs.get('alerta_id')

        try:
            alerta = AlertaORM.objects.get(id=alerta_id)
        except AlertaORM.DoesNotExist:
            raise Http404(f'Alerta {alerta_id} no encontrada.')

        seguimientos = list(
            SeguimientoORM.objects.filter(alerta_id=alerta_id)
            .order_by('-timestamp')
            .values('id', 'actor_id', 'tipo_intervencion', 'observaciones', 'timestamp')
        )

        entries = [
            {
                'id': s['id'],
                'actor_id': s['actor_id'],
                'tipo_intervencion': s['tipo_intervencion'],
                'observaciones': s['observaciones'],
                'timestamp': s['timestamp'].isoformat(),
            }
            for s in seguimientos
        ]

        context['alerta_id'] = alerta.id
        context['alerta'] = {
            'id': alerta.id,
            'modulo': alerta.modulo,
            'estado': alerta.estado,
            'nivel_riesgo': alerta.nivel_riesgo,
            'descripcion': alerta.descripcion,
            'estudiante_id': alerta.estudiante_id,
            'docente_id': alerta.docente_id,
            'timestamp': alerta.timestamp.isoformat(),
        }
        context['seguimientos'] = entries
        return context


class AlertDetailView(TemplateView):
    template_name = 'dashboard/alert_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        alerta_id = kwargs.get('alerta_id')
        context['alerta_id'] = alerta_id

        try:
            alerta = AlertaORM.objects.get(id=alerta_id)
        except AlertaORM.DoesNotExist:
            raise Http404(f'Alerta {alerta_id} no encontrada.')

        estudiante = UsuarioORM.objects.filter(id=alerta.estudiante_id).values(
            'first_name', 'last_name'
        ).first()
        estudiante_nombre = f"Estudiante #{alerta.estudiante_id}"
        if estudiante:
            estudiante_nombre = (
                f"{estudiante.get('first_name') or ''} {estudiante.get('last_name') or ''}"
            ).strip() or estudiante_nombre

        seguimientos = list(
            SeguimientoORM.objects.filter(alerta_id=alerta_id)
            .order_by('-timestamp')
            .values('id', 'actor_id', 'tipo_intervencion', 'observaciones', 'timestamp')
        )
        entries = [
            {
                'id': s['id'],
                'actor_id': s['actor_id'],
                'tipo_intervencion': s['tipo_intervencion'],
                'observaciones': s['observaciones'],
                'timestamp': s['timestamp'].isoformat(),
            }
            for s in seguimientos
        ]

        context['alerta'] = {
            'id': alerta.id,
            'modulo': alerta.modulo,
            'estado': alerta.estado,
            'nivel_riesgo': alerta.nivel_riesgo,
            'descripcion': alerta.descripcion,
            'estudiante_id': alerta.estudiante_id,
            'estudiante_nombre': estudiante_nombre,
            'sede_id': None,
            'docente_id': alerta.docente_id,
            'creado_por': f"Usuario #{alerta.docente_id}",
            'created_at': alerta.timestamp.isoformat(),
            'updated_at': alerta.timestamp.isoformat(),
        }
        context['seguimientos'] = entries
        return context

class PasswordResetRequestView(TemplateView):
    template_name = 'auth/password_reset_request.html'


class PasswordResetConfirmView(TemplateView):
    template_name = 'auth/password_reset_confirm.html'


class ImportacionesAdminView(TemplateView):
    template_name = 'dashboard/importaciones.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        repo = ImportacionLogRepositorioDB()
        context['carga_masiva_logs'] = repo.listar(tipo='carga_masiva', limite=20)
        context['delta_csv_logs'] = repo.listar(tipo='delta_csv', limite=20)
        return context

    def post(self, request, *args, **kwargs):
        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, TypeError):
            return JsonResponse({'ok': False, 'error': 'JSON invalido'}, status=400)

        tipo = data.get('tipo')
        if tipo not in ('carga_masiva', 'delta_csv'):
            return JsonResponse({'ok': False, 'error': 'Tipo invalido'}, status=400)

        archivo = data.get('archivo', 'desconocido.csv')
        actor_id = data.get('actor_id', 0)
        resultado = data.get('resultado', {})
        estado = 'exitoso' if resultado.get('exito') else 'fallido'

        repo = ImportacionLogRepositorioDB()
        repo.guardar(tipo=tipo, archivo=archivo, actor_id=actor_id, resultado=resultado, estado=estado)

        return JsonResponse({'ok': True})


class PerfilEstudianteView(TemplateView):
    template_name = 'dashboard/perfil_estudiante.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        student_id = kwargs.get('student_id')
        ahora = datetime.now(tz=timezone.utc)

        estudiante = UsuarioORM.objects.filter(id=student_id).first()

        if not estudiante:
            has_data = DatoAcademicoORM.objects.filter(estudiante_id=student_id).exists()
            has_group = GrupoAsignacionORM.objects.filter(estudiante_id=student_id).exists()
            if not has_data and not has_group:
                raise Http404('Estudiante no encontrado.')

            nombre_db = (DatoAcademicoORM.objects.filter(estudiante_id=student_id)
                         .values('nombre').first())
            nombre = nombre_db['nombre'] if nombre_db else f"Estudiante #{student_id}"
            perfil = {
                'id': student_id,
                'full_name': nombre,
                'email': '',
                'sede_id': None,
                'sede_nombre': 'Sin sede',
                'username': '',
                'importado': True,
            }
        else:
            perfil = {
                'id': estudiante.id,
                'full_name': (f"{estudiante.first_name or ''} {estudiante.last_name or ''}").strip() or f"Estudiante #{student_id}",
                'email': estudiante.email or '',
                'sede_id': estudiante.sede_id,
                'sede_nombre': f"Sede #{estudiante.sede_id}" if estudiante.sede_id else "Sin sede",
                'username': estudiante.username or '',
                'importado': False,
            }

        context['student_id'] = student_id
        context['perfil'] = perfil
        context['perfil'] = perfil

        vinculo = VinculoPadreEstudianteORM.objects.filter(
            estudiante_id=student_id, activo=True
        ).order_by('-vinculado_en').first()
        guardian = None
        if vinculo:
            padre = UsuarioORM.objects.filter(id=vinculo.padre_id).first()
            if padre:
                guardian = {
                    'nombre': (f"{padre.first_name or ''} {padre.last_name or ''}").strip() or f"Padre #{padre.id}",
                    'email': padre.email or '',
                    'vinculado_en': vinculo.vinculado_en.isoformat() if vinculo.vinculado_en else None,
                }
        context['guardian'] = guardian

        asignacion = GrupoAsignacionORM.objects.filter(
            estudiante_id=student_id, activo=True
        ).first()
        docente_actual = None
        if asignacion:
            doc = UsuarioORM.objects.filter(id=asignacion.docente_id).first()
            if doc:
                vigente = (
                    asignacion.vigente_hasta
                    and asignacion.vigente_hasta > ahora
                )
                semaforo = 'verde' if vigente else 'rojo'
                if asignacion.novedad_pendiente:
                    semaforo = 'amarillo'
                docente_actual = {
                    'id': doc.id,
                    'nombre': (f"{doc.first_name or ''} {doc.last_name or ''}").strip() or f"Docente #{doc.id}",
                    'email': doc.email or '',
                    'confirmado_en': asignacion.confirmado_en.isoformat() if asignacion.confirmado_en else None,
                    'vigente_hasta': asignacion.vigente_hasta.isoformat() if asignacion.vigente_hasta else None,
                    'semaforo': semaforo,
                    'novedad_pendiente': asignacion.novedad_pendiente,
                }
        context['docente_actual'] = docente_actual

        alertas_qs = AlertaORM.objects.filter(estudiante_id=student_id)
        total_alertas = alertas_qs.count()
        activas = alertas_qs.filter(estado__in=['activa', 'en_seguimiento']).count()
        criticas = alertas_qs.filter(estado__in=['activa', 'en_seguimiento'], nivel_riesgo='critico').count()
        altas = alertas_qs.filter(estado__in=['activa', 'en_seguimiento'], nivel_riesgo='alto').count()
        medias = alertas_qs.filter(estado__in=['activa', 'en_seguimiento'], nivel_riesgo='medio').count()

        recientes = list(alertas_qs.order_by('-timestamp').values(
            'id', 'modulo', 'estado', 'nivel_riesgo', 'descripcion', 'timestamp'
        )[:5])

        for a in recientes:
            a['timestamp'] = a['timestamp'].isoformat() if a['timestamp'] else None
            a['descripcion'] = (a['descripcion'] or '')[:120]

        context['alert_summary'] = {
            'total': total_alertas,
            'activas': activas,
            'criticas': criticas,
            'altas': altas,
            'medias': medias,
            'recientes': recientes,
        }

        datos_academicos = DatoAcademicoORM.objects.filter(estudiante_id=student_id)
        academico = None
        if datos_academicos.exists():
            notas = list(datos_academicos.values_list('nota', flat=True))
            promedio = sum(notas) / len(notas) if notas else 0
            materias = datos_academicos.values('asignatura').distinct().count()
            riesgo = any(n == 0 for n in notas)
            academico = {
                'promedio': round(promedio, 1),
                'materias': materias,
                'riesgo': riesgo,
            }
        context['academico'] = academico

        return context


class EstudiantesListView(TemplateView):
    template_name = 'dashboard/listado_estudiantes.html'


from at360.domain.usuario import RolUsuario


class DocenteDashboardView(TemplateView):
    template_name = 'dashboard/docente_dashboard.html'


class CoordinadorDashboardView(TemplateView):
    template_name = 'dashboard/coordinador_dashboard.html'

    def dispatch(self, request, *args, **kwargs):
        from at360.adapters.api.auth.resolvers import resolve_domain_user
        from at360.domain.usuario import NivelAcceso
        from django.shortcuts import redirect

        usuario = resolve_domain_user(request.user)
        if usuario is None:
            return redirect('login')
        if usuario.nivel_acceso < NivelAcceso.COORDINADOR:
            return redirect('login')
        return super().dispatch(request, *args, **kwargs)


class RectorDashboardView(TemplateView):
    template_name = 'dashboard/rector_dashboard.html'


class AdminTIDashboardView(TemplateView):
    template_name = 'dashboard/admin_dashboard.html'


class AprobarAlertaView(TemplateView):
    template_name = 'dashboard/aprobar_alerta.html'

    def dispatch(self, request, *args, **kwargs):
        from at360.adapters.api.auth.resolvers import resolve_domain_user
        from at360.domain.usuario import NivelAcceso
        from django.shortcuts import redirect

        usuario = resolve_domain_user(request.user)
        if usuario is None:
            return redirect('login')
        if usuario.nivel_acceso < NivelAcceso.COORDINADOR:
            return redirect('alert-detail', alerta_id=kwargs.get('alerta_id'))
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        alerta_id = kwargs.get('alerta_id')
        context['alerta_id'] = alerta_id

        try:
            alerta = AlertaORM.objects.get(id=alerta_id)
        except AlertaORM.DoesNotExist:
            raise Http404(f'Alerta {alerta_id} no encontrada.')

        estudiante = UsuarioORM.objects.filter(id=alerta.estudiante_id).values(
            'first_name', 'last_name'
        ).first()
        estudiante_nombre = f"Estudiante #{alerta.estudiante_id}"
        if estudiante:
            estudiante_nombre = (
                f"{estudiante.get('first_name') or ''} {estudiante.get('last_name') or ''}"
            ).strip() or estudiante_nombre

        cs = alerta.checklist_sed or {}
        checklist_items = [
            {
                'key': 'descripcion_hechos',
                'label': 'Descripci\u00f3n de Hechos (tiempo, modo y lugar)',
                'completo': bool(cs.get('descripcion')),
                'valor': cs.get('descripcion', ''),
            },
            {
                'key': 'fecha_incidente',
                'label': 'Fecha y hora del incidente',
                'completo': bool(cs.get('fecha_incidente')),
                'valor': cs.get('fecha_incidente', ''),
            },
            {
                'key': 'estado_nna',
                'label': 'Estado del NNA al momento',
                'completo': bool(cs.get('estado_nna')),
                'valor': cs.get('estado_nna', ''),
            },
            {
                'key': 'registro_acciones',
                'label': 'Registro de Acciones tomadas',
                'completo': bool(alerta.registro_acciones),
                'valor': alerta.registro_acciones or '',
            },
            {
                'key': 'testigos_evidencias',
                'label': 'Testigos / Evidencias',
                'completo': bool(alerta.testigos_evidencias),
                'valor': alerta.testigos_evidencias or 'No registrado',
            },
        ]
        checklist_completo = all(
            item['completo'] for item in checklist_items if item['key'] != 'testigos_evidencias'
        )

        context['alerta'] = {
            'id': alerta.id,
            'modulo': alerta.modulo,
            'estado': alerta.estado,
            'nivel_riesgo': alerta.nivel_riesgo,
            'descripcion': alerta.descripcion,
            'estudiante_id': alerta.estudiante_id,
            'estudiante_nombre': estudiante_nombre,
            'docente_id': alerta.docente_id,
            'fecha_incidente': alerta.fecha_incidente.isoformat() if alerta.fecha_incidente else None,
            'estado_nna': alerta.estado_nna,
            'timestamp': alerta.timestamp.isoformat() if alerta.timestamp else None,
        }
        context['checklist_items'] = checklist_items
        context['checklist_completo'] = checklist_completo
        context['ya_validada'] = alerta.estado == 'validada'
        context['ya_cerrada'] = alerta.estado == 'cerrada'
        return context


class CentroNotificacionesView(TemplateView):
    template_name = 'dashboard/centro_notificaciones.html'


class DashboardRedirectView(TemplateView):
    def get(self, request, *args, **kwargs):
        from at360.adapters.api.auth.resolvers import resolve_domain_user
        actor = resolve_domain_user(request.user)
        if actor is None:
            from django.shortcuts import redirect
            return redirect('login')
        if actor.rol == RolUsuario.DOCENTE:
            from django.shortcuts import redirect
            return redirect('docente-dashboard')
        if actor.rol == RolUsuario.RECTOR:
            from django.shortcuts import redirect
            return redirect('rector-dashboard')
        if actor.rol == RolUsuario.ADMIN_TI:
            from django.shortcuts import redirect
            return redirect('admin-dashboard')
        if actor.rol in (RolUsuario.COORDINADOR,):
            from django.shortcuts import redirect
            return redirect('coordinador-dashboard')
        from django.shortcuts import redirect
        return redirect('login')


class GrupoConfirmacionView(TemplateView):
    template_name = 'dashboard/grupo_confirmacion.html'


class TraspasoView(TemplateView):
    template_name = 'dashboard/traspaso.html'


class ParentLinksManagementView(TemplateView):
    template_name = 'dashboard/parent_links_management.html'

    def dispatch(self, request, *args, **kwargs):
        from at360.adapters.api.auth.resolvers import resolve_domain_user
        from at360.domain.usuario import NivelAcceso
        from django.shortcuts import redirect

        usuario = resolve_domain_user(request.user)
        if usuario is None:
            return redirect('login')
        if usuario.nivel_acceso < NivelAcceso.COORDINADOR:
            return redirect('login')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from at360.adapters.api.auth.resolvers import resolve_domain_user
        from at360.adapters.db.usuarios.models import UsuarioORM

        usuario = resolve_domain_user(self.request.user)
        sede_id = usuario.sede_id if usuario else None
        if sede_id:
            estudiantes_sede = set(UsuarioORM.objects.filter(
                sede_id=sede_id, rol='Estudiante'
            ).values_list('id', flat=True))
        else:
            estudiantes_sede = None

        vinculos_qs = VinculoPadreEstudianteORM.objects.all().order_by('-vinculado_en')
        if estudiantes_sede is not None:
            vinculos_qs = vinculos_qs.filter(estudiante_id__in=estudiantes_sede)
        vinculos = list(vinculos_qs.values(
            'padre_id',
            'estudiante_id',
            'activo',
            'vinculado_en',
            'revocado_en',
            'razon_revocacion',
        ))
        padres_ids = sorted({v['padre_id'] for v in vinculos})
        padres = {
            p['id']: p
            for p in UsuarioORM.objects.filter(id__in=padres_ids).values(
                'id', 'email', 'first_name', 'last_name', 'sede_id'
            )
        }

        rows = []
        for v in vinculos:
            padre = padres.get(v['padre_id'])
            nombre = ""
            correo = ""
            sede_id = None
            if padre:
                nombre = (f"{padre.get('first_name') or ''} {padre.get('last_name') or ''}").strip()
                correo = padre.get('email') or ""
                sede_id = padre.get('sede_id')
            rows.append({
                'padre_id': v['padre_id'],
                'padre_nombre': nombre or correo or f"Padre #{v['padre_id']}",
                'padre_correo': correo,
                'sede_id': sede_id,
                'estudiante_id': v['estudiante_id'],
                'activo': v['activo'],
                'vinculado_en': v['vinculado_en'].isoformat() if v['vinculado_en'] else None,
                'revocado_en': v['revocado_en'].isoformat() if v['revocado_en'] else None,
                'razon_revocacion': v['razon_revocacion'] or "",
            })

        context['vinculos'] = rows
        return context


class SeedDemoView(TemplateView):
    template_name = 'admin/seed_demo.html'

    def post(self, request, *args, **kwargs):
        from django.http import JsonResponse
        from scripts.generar_demo_completo import generar_usuarios, generar_padres, generar_estudiantes
        from scripts.generar_demo_completo import generar_academicos, generar_alertas
        from scripts.generar_demo_completo import generar_seguimientos, generar_vinculos
        from scripts.generar_demo_completo import seed_db

        try:
            usuarios = generar_usuarios()
            padres = generar_padres()
            todos_usuarios = usuarios + padres
            estudiantes = generar_estudiantes()
            todos_usuarios += estudiantes

            docentes_emails = [u[1] for u in usuarios if u[0] == 'Docente']
            estudiantes_emails = [u[1] for u in estudiantes]

            academicos = generar_academicos(docentes_emails, estudiantes_emails)
            alertas = generar_alertas(estudiantes_emails, docentes_emails)
            seguimientos = generar_seguimientos(alertas)
            vinculos = generar_vinculos(estudiantes_emails)

            seed_db(todos_usuarios, academicos, alertas, seguimientos, vinculos)

            return JsonResponse({
                'ok': True,
                'usuarios': len(todos_usuarios),
                'academicos': len(academicos),
                'alertas': len(alertas),
                'seguimientos': len(seguimientos),
                'vinculos': len(vinculos),
                'password': 'Demo1234!',
                'admin': 'admin@colegio.edu',
            })
        except Exception as e:
            return JsonResponse({'ok': False, 'error': str(e)}, status=500)
