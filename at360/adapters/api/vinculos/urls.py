from django.urls import path
from .views import GenerarOTPView, RegistroPadreView, RevocarAccesoView

urlpatterns = [
    path('generar-otp/', GenerarOTPView.as_view(), name='generar-otp'),
    path('registro-padre/', RegistroPadreView.as_view(), name='registro-padre'),
    path('revocar/<int:padre_id>/', RevocarAccesoView.as_view(), name='revocar-acceso'),
]
