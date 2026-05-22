from django.urls import path
from .traspaso_api import (
    IniciarTraspasoView,
    PendientesReceptorView,
    AceptarTraspasoView,
    RechazarTraspasoView,
    EnviadosView,
)

urlpatterns = [
    path('',                        IniciarTraspasoView.as_view(),    name='traspaso-iniciar'),
    path('pendientes/',             PendientesReceptorView.as_view(), name='traspaso-pendientes'),
    path('enviados/',               EnviadosView.as_view(),           name='traspaso-enviados'),
    path('<int:traspaso_id>/aceptar/',  AceptarTraspasoView.as_view(),   name='traspaso-aceptar'),
    path('<int:traspaso_id>/rechazar/', RechazarTraspasoView.as_view(),  name='traspaso-rechazar'),
]
