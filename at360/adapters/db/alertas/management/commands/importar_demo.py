"""
Management command para importar dataset demo completo desde CSV con secciones.

Uso:
    python manage.py importar_demo demo_completo.csv

El CSV debe tener secciones con el formato:
    ### SECCION,USUARIOS
    ### SECCION,PADRES
    ### SECCION,ESTUDIANTES
    ### SECCION,ACADEMICOS
    ### SECCION,ALERTAS
    ### SECCION,SEGUIMIENTOS
    ### SECCION,VINCULOS
"""

import csv, random
from datetime import datetime, timezone, timedelta
from django.core.management.base import BaseCommand
from django.db import transaction
from at360.adapters.db.usuarios.models import UsuarioORM, LogAuditoriaORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.datos.models import DatoAcademicoORM, ImportacionLogORM
from at360.adapters.db.grupos.models import GrupoAsignacionORM
from at360.adapters.db.seguimientos.models import SeguimientoORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM

ROL_NIVEL = {
    'AdminTI': 5, 'Rector': 4, 'Coordinador': 3,
    'Docente': 2, 'Estudiante': 1, 'Padre': 1,
}


class Command(BaseCommand):
    help = 'Importa dataset demo completo desde CSV con secciones.'

    def add_arguments(self, parser):
        parser.add_argument('csv_path', type=str, help='Ruta al archivo CSV')

    def handle(self, *args, **options):
        path = options['csv_path']
        self.stdout.write(f'Leyendo CSV: {path}')

        secciones = self._parse_csv(path)
        self.stdout.write(f'Secciones encontradas: {list(secciones.keys())}')

        with transaction.atomic():
            self._limpiar_bd()
            email_to_id = {}
            ahora = datetime.now(tz=timezone.utc)

            # 1. Usuarios no-estudiantes
            if 'USUARIOS' in secciones:
                creados = self._crear_usuarios(secciones['USUARIOS'], email_to_id)
                self.stdout.write(f'  Usuarios creados: {creados}')

            # 2. Padres
            if 'PADRES' in secciones:
                creados = self._crear_usuarios(secciones['PADRES'], email_to_id)
                self.stdout.write(f'  Padres creados: {creados}')

            # 3. Estudiantes
            if 'ESTUDIANTES' in secciones:
                creados = self._crear_usuarios(secciones['ESTUDIANTES'], email_to_id)
                self.stdout.write(f'  Estudiantes creados: {creados}')

            # 4. Academicos + asignaciones grupo
            alertas_mod6 = 0
            grupos = set()
            if 'ACADEMICOS' in secciones:
                rows = secciones['ACADEMICOS']
                for r in rows:
                    est_email, doc_email, asignatura, nota_str, nmat_str = r
                    DatoAcademicoORM.objects.create(
                        estudiante_id=email_to_id[est_email],
                        nombre=est_email.split('@')[0],
                        asignatura=asignatura,
                        nota=float(nota_str),
                        num_matriculas=int(nmat_str),
                        docente_id=email_to_id[doc_email],
                    )
                    # Asignacion grupo (una por par docente-estudiante)
                    key = (email_to_id[doc_email], email_to_id[est_email])
                    if key not in grupos:
                        grupos.add(key)
                        GrupoAsignacionORM.objects.get_or_create(
                            docente_id=email_to_id[doc_email],
                            estudiante_id=email_to_id[est_email],
                            defaults={
                                'nombre_estudiante': est_email.split('@')[0],
                                'confirmado_en': ahora,
                                'vigente_hasta': ahora + timedelta(days=15),
                                'activo': True,
                                'novedad_pendiente': False,
                            }
                        )
                    # Alertas MOD-06 automaticas
                    nota = float(nota_str)
                    nmat = int(nmat_str)
                    if nota == 0.0 or nmat >= 3:
                        if not AlertaORM.objects.filter(
                            estudiante_id=email_to_id[est_email],
                            modulo='MOD-06',
                        ).exists():
                            AlertaORM.objects.create(
                                modulo='MOD-06', estado='activa', nivel_riesgo='medio',
                                descripcion=f'Indicador indirecto detectado — {asignatura} | nota={nota} | matriculas={nmat}',
                                estudiante_id=email_to_id[est_email],
                                docente_id=email_to_id[doc_email],
                            )
                            alertas_mod6 += 1

                self.stdout.write(f'  Academicos importados: {len(rows)}')
                self.stdout.write(f'  Asignaciones grupo: {len(grupos)}')
                self.stdout.write(f'  Alertas MOD-06 generadas: {alertas_mod6}')

            # 5. Alertas manuales
            if 'ALERTAS' in secciones:
                rows = secciones['ALERTAS']
                for r in rows:
                    est_email, doc_email, modulo, nivel, estado, desc, \
                        fecha_inc, estado_nna, ck_desc, ck_fecha, ck_estado = r
                    AlertaORM.objects.create(
                        modulo=modulo, estado=estado, nivel_riesgo=nivel,
                        descripcion=desc,
                        estudiante_id=email_to_id[est_email],
                        docente_id=email_to_id[doc_email],
                        fecha_incidente=datetime.fromisoformat(fecha_inc) if fecha_inc else None,
                        estado_nna=estado_nna or None,
                        registro_acciones='Acciones registradas segun protocolo.',
                        testigos_evidencias='Docente y orientacion escolar.',
                        checklist_sed={
                            'descripcion': ck_desc,
                            'fecha_incidente': ck_fecha,
                            'estado_nna': ck_estado,
                        } if ck_desc else None,
                    )
                self.stdout.write(f'  Alertas manuales: {len(rows)}')

            # 6. Escalamientos (auditoria)
            alertas_activas = AlertaORM.objects.filter(estado='activa').order_by('?')[:5]
            for al in alertas_activas:
                LogAuditoriaORM.objects.create(
                    actor_correo='sistema@at360.interno',
                    evento='ALERTA_ESCALADA',
                    detalle={
                        'alerta_id': al.pk,
                        'estudiante_id': al.estudiante_id,
                        'nivel_riesgo': al.nivel_riesgo,
                    },
                    timestamp=ahora - timedelta(hours=random.randint(1, 48)),
                )
            self.stdout.write(f'  Escalamientos (logs): {len(alertas_activas)}')

            # 7. Seguimientos
            if 'SEGUIMIENTOS' in secciones:
                rows = secciones['SEGUIMIENTOS']
                for r in rows:
                    act_email, est_email, modulo, tipo, obs = r
                    alerta = AlertaORM.objects.filter(
                        estudiante_id=email_to_id[est_email],
                        modulo=modulo,
                    ).first()
                    if alerta:
                        SeguimientoORM.objects.create(
                            alerta_id=alerta.pk,
                            actor_id=email_to_id[act_email],
                            tipo_intervencion=tipo,
                            observaciones=obs,
                        )
                self.stdout.write(f'  Seguimientos: {len(rows)}')

            # 8. Vinculos padre-estudiante
            if 'VINCULOS' in secciones:
                rows = secciones['VINCULOS']
                for r in rows:
                    p_email, est_email = r
                    if p_email in email_to_id and est_email in email_to_id:
                        VinculoPadreEstudianteORM.objects.create(
                            padre_id=email_to_id[p_email],
                            estudiante_id=email_to_id[est_email],
                            vinculado_en=ahora - timedelta(days=random.randint(5, 60)),
                            activo=True,
                        )
                self.stdout.write(f'  Vinculos padre: {len(rows)}')

            # 9. Log de importacion
            ImportacionLogORM.objects.create(
                tipo='carga_masiva', archivo=path.split('\\')[-1],
                actor_id=email_to_id.get('admin@colegio.edu', 1),
                resultado={
                    'registros': len(secciones.get('ACADEMICOS', [])),
                    'alertas_generadas': AlertaORM.objects.count(),
                    'estudiantes': len(secciones.get('ESTUDIANTES', [])),
                    'exito': True,
                },
                estado='exitoso',
            )

        self.stdout.write(self.style.SUCCESS(
            '\n=== DEMO IMPORTADO EXITOSAMENTE ===\n'
            f'  Usuarios: {len(email_to_id)}\n'
            f'  Academicos: {len(secciones.get("ACADEMICOS", []))}\n'
            f'  Alertas totales: {AlertaORM.objects.count()}\n'
            f'  Password comun: Demo1234!\n'
            f'  HUB: admin@colegio.edu / Demo1234!'
        ))

    def _parse_csv(self, path):
        """Parsea CSV en secciones. Retorna dict {SECCION: [rows]}."""
        secciones = {}
        current_section = None
        current_headers = None

        with open(path, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            for row in reader:
                if not row or all(c.strip() == '' for c in row):
                    continue
                if row[0].strip().upper() == '### SECCION' and len(row) >= 2:
                    current_section = row[1].strip()
                    current_headers = None
                    secciones[current_section] = []
                    continue
                if current_section is None:
                    continue
                # Si es header (columnas), guardar
                if current_headers is None:
                    current_headers = row
                    continue
                # Es data row
                if len(row) >= len(current_headers):
                    secciones[current_section].append(row[:len(current_headers)])

        return secciones

    def _limpiar_bd(self):
        SeguimientoORM.objects.all().delete()
        AlertaORM.objects.all().delete()
        GrupoAsignacionORM.objects.all().delete()
        DatoAcademicoORM.objects.all().delete()
        VinculoPadreEstudianteORM.objects.all().delete()
        ImportacionLogORM.objects.all().delete()
        LogAuditoriaORM.objects.all().delete()
        UsuarioORM.objects.all().delete()
        self.stdout.write('  BD limpiada.')

    def _crear_usuarios(self, rows, email_to_id):
        count = 0
        for r in rows:
            rol, email, password, nombre, apellido, sede_id = r[:6]
            if email in email_to_id:
                continue
            user = UsuarioORM.objects.create_user(
                username=email, email=email,
                password=password, rol=rol,
                nivel_acceso=ROL_NIVEL.get(rol, 1),
                sede_id=int(sede_id),
                first_name=nombre, last_name=apellido,
            )
            email_to_id[email] = user.pk
            count += 1
        return count
