from django.urls import path
from .alerta_api import AlertaCreateView, AlertaListView

urlpatterns = [
    path('', AlertaListView.as_view(), name='alerta-list'),
    path('registrar/', AlertaCreateView.as_view(), name='alerta-registrar'),
]
