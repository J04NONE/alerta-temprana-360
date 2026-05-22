from django.urls import path

from .views import CoordinadorDashboardApiView, DocenteDashboardApiView, RectorDashboardApiView, AdminTIDashboardApiView


urlpatterns = [
    path('coordinador/', CoordinadorDashboardApiView.as_view(), name='dashboard-coordinador-api'),
    path('docente/', DocenteDashboardApiView.as_view(), name='dashboard-docente-api'),
    path('rector/', RectorDashboardApiView.as_view(), name='dashboard-rector-api'),
    path('admin/', AdminTIDashboardApiView.as_view(), name='dashboard-admin-api'),
]
