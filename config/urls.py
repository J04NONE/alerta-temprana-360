from django.contrib import admin
from django.urls import path, include
from django.http import HttpResponse
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path('api/v1/usuarios/', include('at360.adapters.api.usuarios.urls')),
    path('api/v1/vinculos/', include('at360.adapters.api.vinculos.urls')),
    path('api/v1/alertas/', include('at360.adapters.api.alertas.urls')),
    path('api/v1/alertas/<int:alerta_id>/seguimientos/', include('at360.adapters.api.seguimientos.urls')),
    path('api/v1/auditoria/', include('at360.adapters.api.auditoria.urls')),
    path('api/v1/dashboard/', include('at360.adapters.api.dashboard.urls')),
    path('api/v1/estudiantes/', include('at360.adapters.api.historial.urls')),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/v1/datos/', include('at360.adapters.api.datos.urls')),
    path('api/v1/grupo/', include('at360.adapters.api.grupos.urls')),
    path('api/v1/password-reset/', include('at360.adapters.api.password_reset.urls')),
    path('api/v1/traspasos/', include('at360.adapters.api.traspasos.urls')),
    path('api/v1/notificaciones/', include('at360.adapters.api.notificaciones.urls')),
    path('admin/', admin.site.urls),
    path('favicon.ico', lambda request: HttpResponse(status=204)),
    path('', include('at360.adapters.web.urls')),
]
