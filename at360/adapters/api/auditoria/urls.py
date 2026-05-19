from django.urls import path
from .views import AuditoriaLogListView

urlpatterns = [
    path('logs/', AuditoriaLogListView.as_view(), name='auditoria-logs'),
]
