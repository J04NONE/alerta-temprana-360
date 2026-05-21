from django.urls import path
from .views import AuditoriaLogListView
from .log_validacion_api import LogValidacionView

urlpatterns = [
    path('logs/', AuditoriaLogListView.as_view(), name='auditoria-logs'),
    path('alertas/<int:alerta_id>/validar/', LogValidacionView.as_view(), name='alerta-validar'),
]
