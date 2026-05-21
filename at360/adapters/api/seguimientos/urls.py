from django.urls import path
from .views import SeguimientoCreateView

urlpatterns = [
    path('', SeguimientoCreateView.as_view(), name='seguimiento-registrar'),
]
