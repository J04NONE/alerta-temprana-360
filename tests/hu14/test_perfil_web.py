import pytest
from django.urls import reverse


class TestPerfilURL:
    def test_url_resolves(self):
        url = reverse('perfil-estudiante', kwargs={'student_id': 1})
        assert url == '/estudiantes/1/'

    def test_historial_route_still_works(self):
        url = reverse('student-history-360', kwargs={'student_id': 1})
        assert url == '/estudiantes/1/historial/'

    def test_perfil_before_historial(self):
        perfil = reverse('perfil-estudiante', kwargs={'student_id': 999})
        historial = reverse('student-history-360', kwargs={'student_id': 999})
        assert perfil == '/estudiantes/999/'
        assert historial == '/estudiantes/999/historial/'
