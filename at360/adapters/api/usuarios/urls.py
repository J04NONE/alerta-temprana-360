from django.urls import path
from .views import RegistrarDocenteView

urlpatterns = [
    path('', RegistrarDocenteView.as_view(), name='registrar-docente'),
]
