from django.views.generic import TemplateView


class LoginView(TemplateView):
    template_name = 'registration/login.html'


class NotFoundView(TemplateView):
    template_name = '404.html'


class TeacherManagementView(TemplateView):
    template_name = 'dashboard/teacher_management.html'
