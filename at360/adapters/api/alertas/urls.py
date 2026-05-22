from django.urls import path
from .alerta_api import AlertaCreateView, AlertaListView, AlertaDetailView, RemitirAlertaView
from .validar_api import LogValidacionView
from at360.adapters.api.auditoria.log_validacion_api import LogValidacionView


urlpatterns = [
    path('', AlertaListView.as_view(), name='alerta-list'),
    path('registrar/', AlertaCreateView.as_view(), name='alerta-registrar'),
    path('<int:alerta_id>/', AlertaDetailView.as_view(), name='alerta-detail'),
    path('<int:alerta_id>/remitir/', RemitirAlertaView.as_view(), name='alerta-remitir'),
    path('<int:alerta_id>/validar/', LogValidacionView.as_view(), name='alerta-validar'),
]
