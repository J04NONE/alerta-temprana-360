from django.urls import path
from .carga_masiva_api import CargaMasivaView
from .delta_csv_api import DeltaCSVView

urlpatterns = [
    path('carga-masiva/', CargaMasivaView.as_view(), name='carga-masiva'),
    path('delta/',        DeltaCSVView.as_view(),    name='delta-csv'),
]
