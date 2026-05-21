from django.views.generic import TemplateView
from django.http import Http404
from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.seguimientos.models import SeguimientoORM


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
        context['student_id'] = kwargs.get('student_id')
        context['mock_case'] = self.request.GET.get('mock_case', 'ok')
        context['mock_case_export'] = self.request.GET.get('mock_case_export', 'ok')
        context['demo_role'] = self.request.GET.get('demo_role', '').upper()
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
