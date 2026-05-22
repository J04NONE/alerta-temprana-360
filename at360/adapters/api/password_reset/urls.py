from django.urls import path
from .views import SolicitarResetView, RestablecerView

urlpatterns = [
    path('request/', SolicitarResetView.as_view(), name='password-reset-request'),
    path('confirm/', RestablecerView.as_view(), name='password-reset-confirm'),
]
