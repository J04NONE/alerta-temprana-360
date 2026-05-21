from django.views.generic import TemplateView
from at360.adapters.db.usuarios.models import UsuarioORM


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
