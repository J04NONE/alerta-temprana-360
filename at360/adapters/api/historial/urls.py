from django.urls import path
from .views import HistorialEstudianteView

urlpatterns = [
    path('<int:estudiante_id>/historial/', HistorialEstudianteView.as_view(), name='historial-estudiante'),
]
