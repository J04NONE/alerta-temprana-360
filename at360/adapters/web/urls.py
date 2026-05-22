from django.urls import path
from .views import (
    LoginView,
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
)

urlpatterns = [
    path('', LoginView.as_view(), name='login'),
    path('404/', NotFoundView.as_view(), name='not-found'),
    path('admin/usuarios/', TeacherManagementView.as_view(), name='teacher-management'),
    path('admin/generar-otp/', GenerateOTPView.as_view(), name='generate-otp'),
    path('auth/registro-padre/', ParentRegistrationView.as_view(), name='parent-registration'),
    path('auth/password-reset/', PasswordResetRequestView.as_view(), name='password-reset'),
    path('auth/password-reset/confirm/', PasswordResetConfirmView.as_view(), name='password-reset-confirm'),
    path('alertas/registrar/', AlertRegistrationView.as_view(), name='alert-registration'),
    path('alertas/<int:alerta_id>/', AlertDetailView.as_view(), name='alert-detail'),
    path('alertas/<int:alerta_id>/seguimientos/', AlertFollowUpView.as_view(), name='alert-followup'),
    path('vinculos/padres/', ParentLinksManagementView.as_view(), name='parent-links-management'),
    path('estudiantes/<int:student_id>/historial/', StudentHistory360View.as_view(), name='student-history-360'),
    path('admin/datos/importaciones/', ImportacionesAdminView.as_view(), name='importaciones'),
    path('grupo/', GrupoConfirmacionView.as_view(), name='grupo-confirmacion'),
]
