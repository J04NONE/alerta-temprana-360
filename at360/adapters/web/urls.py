from django.urls import path
from .views import LoginView, NotFoundView, TeacherManagementView, GenerateOTPView, ParentRegistrationView, AlertRegistrationView

urlpatterns = [
    path('', LoginView.as_view(), name='login'),
    path('404/', NotFoundView.as_view(), name='not-found'),
    path('admin/usuarios/', TeacherManagementView.as_view(), name='teacher-management'),
    path('admin/generar-otp/', GenerateOTPView.as_view(), name='generate-otp'),
    path('auth/registro-padre/', ParentRegistrationView.as_view(), name='parent-registration'),
    path('alertas/registrar/', AlertRegistrationView.as_view(), name='alert-registration'),
]
