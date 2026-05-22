from django.urls import path

from .views import CoordinadorDashboardApiView, DocenteDashboardApiView


urlpatterns = [
    path('coordinador/', CoordinadorDashboardApiView.as_view(), name='dashboard-coordinador-api'),
    path('docente/', DocenteDashboardApiView.as_view(), name='dashboard-docente-api'),
]
