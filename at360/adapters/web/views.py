from django.http import Http404
from django.views.generic import TemplateView
from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.seguimientos.models import SeguimientoORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM


class LoginView(TemplateView):
    template_name = 'registration/login.html'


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
        return context


class StudentHistory360View(TemplateView):
    template_name = 'dashboard/student_history_360.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        student_id = kwargs.get('student_id')
        context['student_id'] = student_id
        context['mock_case'] = self.request.GET.get('mock_case', 'real')
        context['mock_case_export'] = self.request.GET.get('mock_case_export', 'real')
        context['demo_role'] = self.request.GET.get('demo_role', '').upper()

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
        context['mock_case'] = self.request.GET.get('mock_case', 'real')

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

class ParentLinksManagementView(TemplateView):
    template_name = 'dashboard/parent_links_management.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        vinculos = list(
            VinculoPadreEstudianteORM.objects.all()
            .order_by('-vinculado_en')
            .values(
                'padre_id',
                'estudiante_id',
                'activo',
                'vinculado_en',
                'revocado_en',
                'razon_revocacion',
            )
        )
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
