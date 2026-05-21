"""
Management command HU-11 — Expiración de Traspasos de Responsabilidad.

Uso:
    python manage.py check_traspasos_expirados

En Railway se programa como Cron Job con la expresión 0 * * * *
para ejecutarse cada hora y marcar como expirados los traspasos
que llevan más de 48 horas sin respuesta, generando alerta al Rector.
"""

import logging
from datetime import datetime, timezone, timedelta

from django.core.management.base import BaseCommand

from at360.adapters.db.traspasos.models import TraspasoResponsabilidadORM
from at360.adapters.db.usuarios.repositories import DjangoAuditoriaRepository

logger = logging.getLogger(__name__)

ACTOR_SISTEMA  = 'sistema@at360.interno'
HORAS_LIMITE   = 48


class Command(BaseCommand):
    help = 'Marca como expirados los traspasos sin respuesta tras 48 h (HU-11).'

    def handle(self, *args, **options):
        limite = datetime.now(tz=timezone.utc) - timedelta(hours=HORAS_LIMITE)

        pendientes_vencidos = TraspasoResponsabilidadORM.objects.filter(
            estado='pendiente',
            creado_en__lt=limite,
        )

        count = 0
        auditoria = DjangoAuditoriaRepository()

        for traspaso in pendientes_vencidos:
            traspaso.estado = 'expirado'
            traspaso.save(update_fields=['estado'])

            auditoria.registrar(
                actor_correo = ACTOR_SISTEMA,
                evento       = 'TRASPASO_EXPIRADO',
                detalle      = {
                    'traspaso_id':          traspaso.id,
                    'estudiante_id':        traspaso.estudiante_id,
                    'docente_origen_id':    traspaso.docente_origen_id,
                    'docente_receptor_id':  traspaso.docente_receptor_id,
                    'creado_en':            str(traspaso.creado_en),
                },
            )
            # Stub notificación al Rector — reemplazar con servicio externo real
            logger.warning(
                '[HU-11] TRASPASO_EXPIRADO | traspaso_id=%s | estudiante_id=%s | '
                'origen=%s | receptor=%s — notificacion al Rector pendiente.',
                traspaso.id, traspaso.estudiante_id,
                traspaso.docente_origen_id, traspaso.docente_receptor_id,
            )
            count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'check_traspasos_expirados: {count} traspaso(s) marcados como expirados.'
            )
        )
