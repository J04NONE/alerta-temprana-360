from django.urls import path
from .carga_masiva_api import CargaMasivaView

urlpatterns = [
    path('carga-masiva/', CargaMasivaView.as_view(), name='carga-masiva'),
]
