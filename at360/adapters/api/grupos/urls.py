from django.urls import path
from .grupo_api import GrupoListView, ConfirmarGrupoView, RemoverEstudianteView

urlpatterns = [
    path('', GrupoListView.as_view(), name='grupo-list'),
    path('confirmar/', ConfirmarGrupoView.as_view(), name='grupo-confirmar'),
    path('remover/<int:estudiante_id>/', RemoverEstudianteView.as_view(), name='grupo-remover'),
]
