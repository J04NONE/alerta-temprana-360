from django.urls import path

from .views import CoordinadorDashboardApiView


urlpatterns = [
    path('coordinador/', CoordinadorDashboardApiView.as_view(), name='dashboard-coordinador-api'),
]
