from django.urls import path
from .views import GenerarOTPView, RegistroPadreView

urlpatterns = [
    path('generar-otp/', GenerarOTPView.as_view(), name='generar-otp'),
    path('registro-padre/', RegistroPadreView.as_view(), name='registro-padre'),
]
