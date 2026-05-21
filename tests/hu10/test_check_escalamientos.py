"""
Tests de aceptación HU-10 — check_escalamientos management command.
Cubren los dos escenarios Gherkin de Taiga + casos borde de idempotencia.
"""

from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.seguimientos.models import SeguimientoORM
from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM


def _crear_alerta(docente, nivel_riesgo='critico', estado='activa'):
    return AlertaORM.objects.create(
        modulo='MOD-03',
        estado=estado,
        nivel_riesgo=nivel_riesgo,
        descripcion='Test alerta.',
        estudiante_id=77,
        docente_id=docente.pk,
    )


def _hacer_vieja(alerta, horas):
    """Retrodata el timestamp de la alerta (auto_now_add no permite set directo)."""
    AlertaORM.objects.filter(pk=alerta.pk).update(
        timestamp=timezone.now() - timedelta(hours=horas)
    )
    alerta.refresh_from_db()
    return alerta


def _hacer_seguimiento_viejo(seguimiento, horas):
    SeguimientoORM.objects.filter(pk=seguimiento.pk).update(
        timestamp=timezone.now() - timedelta(hours=horas)
    )
    seguimiento.refresh_from_db()
    return seguimiento


class TestHU10CheckEscalamientos(TestCase):

    def setUp(self):
        self.docente = UsuarioORM.objects.create_user(
            username='doc@ied.co', email='doc@ied.co',
            password='Doc1234!', rol='Docente', nivel_acceso=2, sede_id=1,
        )

    # ── Escenario Gherkin 1 ───────────────────────────────────────────────

    def test_alerta_critica_sin_seguimiento_mas_24h_escala(self):
        """
        Dado una alerta crítica sin seguimiento por más de 24 h
        Cuando check_escalamientos se ejecuta
        Entonces se crea LogAuditoriaORM con evento ALERTA_ESCALADA.
        """
        alerta = _hacer_vieja(_crear_alerta(self.docente, 'critico'), horas=25)

        call_command('check_escalamientos')

        log = LogAuditoriaORM.objects.filter(evento='ALERTA_ESCALADA').first()
        self.assertIsNotNone(log)
        self.assertEqual(log.detalle['alerta_id'], alerta.pk)
        self.assertEqual(log.detalle['nivel_riesgo'], 'critico')
        self.assertEqual(log.detalle['docente_id'], self.docente.pk)

    def test_alerta_alta_sin_seguimiento_mas_48h_escala(self):
        alerta = _hacer_vieja(_crear_alerta(self.docente, 'alto'), horas=49)

        call_command('check_escalamientos')

        log = LogAuditoriaORM.objects.filter(evento='ALERTA_ESCALADA').first()
        self.assertIsNotNone(log)
        self.assertEqual(log.detalle['alerta_id'], alerta.pk)

    def test_alerta_media_sin_seguimiento_mas_72h_escala(self):
        alerta = _hacer_vieja(_crear_alerta(self.docente, 'medio'), horas=73)

        call_command('check_escalamientos')

        self.assertEqual(LogAuditoriaORM.objects.filter(evento='ALERTA_ESCALADA').count(), 1)

    # ── Escenario Gherkin 2 ───────────────────────────────────────────────

    def test_seguimiento_reciente_reinicia_contador_no_escala(self):
        """
        Dado que el Docente registró seguimiento hace 10 h en una alerta de 50 h
        Cuando check_escalamientos se ejecuta
        Entonces el sistema NO escala (contador reiniciado).
        """
        alerta = _hacer_vieja(_crear_alerta(self.docente, 'critico'), horas=50)
        seg = SeguimientoORM.objects.create(
            alerta_id=alerta.pk,
            actor_id=self.docente.pk,
            tipo_intervencion='llamada',
            observaciones='Seguimiento registrado.',
        )
        _hacer_seguimiento_viejo(seg, horas=10)   # 10 h < umbral crítico 24 h

        call_command('check_escalamientos')

        self.assertEqual(LogAuditoriaORM.objects.filter(evento='ALERTA_ESCALADA').count(), 0)

    # ── Casos borde de seguridad ──────────────────────────────────────────

    def test_alerta_critica_menos_24h_no_escala(self):
        _hacer_vieja(_crear_alerta(self.docente, 'critico'), horas=23)

        call_command('check_escalamientos')

        self.assertEqual(LogAuditoriaORM.objects.filter(evento='ALERTA_ESCALADA').count(), 0)

    def test_alerta_cerrada_no_se_evalua(self):
        """Las alertas cerradas no deben escalarse, sin importar su antigüedad."""
        _hacer_vieja(_crear_alerta(self.docente, 'critico', estado='cerrada'), horas=100)

        call_command('check_escalamientos')

        self.assertEqual(LogAuditoriaORM.objects.filter(evento='ALERTA_ESCALADA').count(), 0)

    def test_alerta_remitida_no_se_evalua(self):
        _hacer_vieja(_crear_alerta(self.docente, 'critico', estado='remitida'), horas=100)

        call_command('check_escalamientos')

        self.assertEqual(LogAuditoriaORM.objects.filter(evento='ALERTA_ESCALADA').count(), 0)

    def test_escalamiento_es_idempotente_no_duplica_log(self):
        """
        Si el comando se ejecuta dos veces, la alerta ya escalada
        no genera un segundo log ALERTA_ESCALADA.
        """
        _hacer_vieja(_crear_alerta(self.docente, 'critico'), horas=25)

        call_command('check_escalamientos')
        call_command('check_escalamientos')

        self.assertEqual(LogAuditoriaORM.objects.filter(evento='ALERTA_ESCALADA').count(), 1)

    def test_multiples_alertas_solo_las_que_superan_umbral(self):
        """Cuando hay varias alertas, solo escalan las que superaron su umbral."""
        _hacer_vieja(_crear_alerta(self.docente, 'critico'), horas=25)   # escala
        _hacer_vieja(_crear_alerta(self.docente, 'alto'),    horas=20)   # no escala (< 48 h)
        _hacer_vieja(_crear_alerta(self.docente, 'medio'),   horas=73)   # escala

        call_command('check_escalamientos')

        self.assertEqual(LogAuditoriaORM.objects.filter(evento='ALERTA_ESCALADA').count(), 2)
