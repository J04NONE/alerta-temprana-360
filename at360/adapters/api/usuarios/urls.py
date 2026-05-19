from django.urls import path
from .views import RegistrarDocenteView, DocenteListView

urlpatterns = [
    path('', RegistrarDocenteView.as_view(), name='registrar-docente'),
    path('docentes/', DocenteListView.as_view(), name='lista-docentes'),
]
