from django.urls import path
from .views import NotificacionListApiView, NotificacionLeerApiView, NotificacionMarcarTodasLeidasApiView

urlpatterns = [
    path('', NotificacionListApiView.as_view(), name='notificacion-list'),
    path('<int:pk>/leer/', NotificacionLeerApiView.as_view(), name='notificacion-leer'),
    path('marcar-todas-leidas/', NotificacionMarcarTodasLeidasApiView.as_view(), name='notificacion-marcar-todas'),
]
