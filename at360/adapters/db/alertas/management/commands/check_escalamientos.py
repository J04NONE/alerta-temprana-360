"""
Management command HU-10 — Escalamiento Automático de Alerta No Atendida.

Uso:
    python manage.py check_escalamientos

En Railway se programa como Cron Job con la expresión */30 * * * *
para ejecutarse cada 30 minutos, tal como especifica la HU-10.

Lógica:
    1. Carga alertas en estado activa/en_seguimiento.
    2. Para cada una, toma el timestamp del último seguimiento (o el de
       la propia alerta si no tiene seguimientos).
    3. Compara contra ahora usando los umbrales por nivel de riesgo:
       Crítico = 24 h | Alto = 48 h | Medio = 72 h
    4. Las que superaron el umbral, y aún no tienen log ALERTA_ESCALADA,
       se escalan: se crea un registro de auditoría y se registra warning
       en el log del servidor (stub de notificación — email real cuando
       se configure un servicio externo).
"""

import logging
from datetime import datetime, timezone

from django.core.management.base import BaseCommand

from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.seguimientos.models import SeguimientoORM
from at360.adapters.db.usuarios.models import LogAuditoriaORM
from at360.adapters.db.usuarios.repositories import DjangoAuditoriaRepository
from at360.application.dtos.escalacion_dto import AlertaEscalacionDTO
from at360.application.use_cases.escalar_alertas import EscalarAlertasUseCase

logger = logging.getLogger(__name__)

ACTOR_SISTEMA = 'sistema@at360.interno'


class Command(BaseCommand):
    help = 'Escala alertas sin atención que superaron el umbral de tiempo (HU-10).'

    def handle(self, *args, **options):
        ahora = datetime.now(tz=timezone.utc)

        # IDs de alertas ya escaladas — un alert escala una sola vez para
        # evitar notificaciones duplicadas al Coordinador.
        logs_escaladas = LogAuditoriaORM.objects.filter(evento='ALERTA_ESCALADA')
        ya_escaladas: set[int] = {
            log.detalle.get('alerta_id')
            for log in logs_escaladas
            if log.detalle.get('alerta_id') is not None
        }

        alertas_activas = AlertaORM.objects.filter(
            estado__in=['activa', 'en_seguimiento']
        )

        candidatos: list[AlertaEscalacionDTO] = []

        for alerta in alertas_activas:
            if alerta.pk in ya_escaladas:
                continue

            ultimo_seg = (
                SeguimientoORM.objects
                .filter(alerta_id=alerta.pk)
                .order_by('-timestamp')
                .first()
            )
            referencia = ultimo_seg.timestamp if ultimo_seg else alerta.timestamp

            candidatos.append(AlertaEscalacionDTO(
                alerta_id=alerta.pk,
                nivel_riesgo=alerta.nivel_riesgo,
                docente_id=alerta.docente_id,
                estudiante_id=alerta.estudiante_id,
                referencia_timestamp=referencia,
            ))

        a_escalar = EscalarAlertasUseCase().ejecutar(candidatos, ahora)

        auditoria = DjangoAuditoriaRepository()
        for dto in a_escalar:
            auditoria.registrar(
                actor_correo=ACTOR_SISTEMA,
                evento='ALERTA_ESCALADA',
                detalle={
                    'alerta_id':    dto.alerta_id,
                    'nivel_riesgo': dto.nivel_riesgo,
                    'docente_id':   dto.docente_id,
                    'estudiante_id': dto.estudiante_id,
                },
            )
            # Cambiar estado de la alerta a 'escalada'
            AlertaORM.objects.filter(pk=dto.alerta_id).update(estado='escalada')
            # Stub de notificación — cuando se configure email/push, reemplazar
            # este logger.warning por la llamada al servicio de notificaciones.
            logger.warning(
                '[HU-10] ESCALAMIENTO | alerta_id=%s | nivel=%s | '
                'docente_id=%s | estudiante_id=%s — notificación pendiente.',
                dto.alerta_id, dto.nivel_riesgo, dto.docente_id, dto.estudiante_id,
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'check_escalamientos: {len(candidatos)} candidatas evaluadas, '
                f'{len(a_escalar)} escaladas.'
            )
        )
