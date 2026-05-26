from django.urls import path
from django.views.generic import RedirectView
from django.http import HttpResponseRedirect
from django.urls import reverse
from .views import (
    LoginView,
    LogoutView,
    NotFoundView,
    TeacherManagementView,
    GenerateOTPView,
    ParentRegistrationView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    AlertRegistrationView,
    StudentHistory360View,
    AlertFollowUpView,
    AlertDetailView,
    ParentLinksManagementView,
    ImportacionesAdminView,
    GrupoConfirmacionView,
    TraspasoView,
    PerfilEstudianteView,
    EstudiantesListView,
    DocenteDashboardView,
    CoordinadorDashboardView,
    RectorDashboardView,
    AdminTIDashboardView,
    DashboardRedirectView,
    CentroNotificacionesView,
    AprobarAlertaView,
    SeedDemoView,
)


class EstudianteAlertaNuevaRedirect(RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        student_id = kwargs.get('student_id')
        return reverse('alert-registration') + f'?estudiante_id={student_id}'


class SeguimientoNuevoRedirect(RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        alerta_id = kwargs.get('alerta_id')
        return reverse('alert-followup', kwargs={'alerta_id': alerta_id})


class HandOffRedirect(RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        student_id = kwargs.get('student_id')
        return reverse('traspaso') + f'?estudiante_id={student_id}'

urlpatterns = [
    path('', LoginView.as_view(), name='login'),
    path('auth/logout/', LogoutView.as_view(), name='logout'),
    path('404/', NotFoundView.as_view(), name='not-found'),
    path('admin/usuarios/', TeacherManagementView.as_view(), name='teacher-management'),
    path('admin/generar-otp/', GenerateOTPView.as_view(), name='generate-otp'),
    path('auth/registro-padre/', ParentRegistrationView.as_view(), name='parent-registration'),
    path('auth/password-reset/', PasswordResetRequestView.as_view(), name='password-reset'),
    path('auth/password-reset/confirm/', PasswordResetConfirmView.as_view(), name='password-reset-confirm'),
    path('alertas/registrar/', AlertRegistrationView.as_view(), name='alert-registration'),
    path('alertas/<int:alerta_id>/', AlertDetailView.as_view(), name='alert-detail'),
    path('alertas/<int:alerta_id>/seguimientos/', AlertFollowUpView.as_view(), name='alert-followup'),
    path('alertas/<int:alerta_id>/aprobar/', AprobarAlertaView.as_view(), name='aprobar-alerta'),
    path('vinculos/padres/', ParentLinksManagementView.as_view(), name='parent-links-management'),
    path('estudiantes/', EstudiantesListView.as_view(), name='lista-estudiantes'),
    path('estudiantes/<int:student_id>/', PerfilEstudianteView.as_view(), name='perfil-estudiante'),
    path('estudiantes/<int:student_id>/historial/', StudentHistory360View.as_view(), name='student-history-360'),
    path('dashboard/', DashboardRedirectView.as_view(), name='dashboard-redirect'),
    path('dashboard/docente/', DocenteDashboardView.as_view(), name='docente-dashboard'),
    path('dashboard/coordinador/', CoordinadorDashboardView.as_view(), name='coordinador-dashboard'),
    path('dashboard/rector/', RectorDashboardView.as_view(), name='rector-dashboard'),
    path('dashboard/admin/', AdminTIDashboardView.as_view(), name='admin-dashboard'),
    path('admin/datos/importaciones/', ImportacionesAdminView.as_view(), name='importaciones'),
    path('admin/seed-demo/', SeedDemoView.as_view(), name='seed-demo'),
    path('grupo/', GrupoConfirmacionView.as_view(), name='grupo-confirmacion'),
    path('traspaso/', TraspasoView.as_view(), name='traspaso'),
    path('notificaciones/', CentroNotificacionesView.as_view(), name='centro-notificaciones'),
    # Canonical route aliases
    path('auth/login/', RedirectView.as_view(url='/', permanent=True), name='login-canonical'),
    path('confirmacion/grupo/', RedirectView.as_view(url='/grupo/', permanent=True), name='confirmacion-grupo'),
    path('admin/carga-delta/', RedirectView.as_view(url='/admin/datos/importaciones/', permanent=True), name='admin-carga-delta'),
    path('admin/vinculos-padres/', RedirectView.as_view(url='/vinculos/padres/', permanent=True), name='admin-vinculos-padres'),
    path('estudiantes/<int:student_id>/alertas/nueva/', EstudianteAlertaNuevaRedirect.as_view(), name='estudiante-alerta-nueva'),
    path('alertas/<int:alerta_id>/seguimiento/nuevo/', SeguimientoNuevoRedirect.as_view(), name='alerta-seguimiento-nuevo'),
    path('estudiantes/<int:student_id>/hand-off/', HandOffRedirect.as_view(), name='estudiante-hand-off'),
]
