from django.urls import path
from .alerta_api import AlertaCreateView

urlpatterns = [
    path('registrar/', AlertaCreateView.as_view(), name='alerta-registrar'),
]
