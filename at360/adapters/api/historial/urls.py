from django.urls import path

from .views import EstudianteListApiView, HistorialEstudianteView


urlpatterns = [
    path('', EstudianteListApiView.as_view(), name='lista-estudiantes-api'),
    path('<int:estudiante_id>/historial/', HistorialEstudianteView.as_view(), name='historial-estudiante'),
]
