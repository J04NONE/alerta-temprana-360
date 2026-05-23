import django, os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.grupos.models import GrupoAsignacionORM
from at360.adapters.db.datos.models import DatoAcademicoORM, ImportacionLogORM
from at360.adapters.db.usuarios.models import LogAuditoriaORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM
from at360.adapters.db.seguimientos.models import SeguimientoORM
from datetime import datetime, timezone, timedelta

pwd = 'Demo1234!'

admin = UsuarioORM.objects.create_user(
    username='admin@ied.co', email='admin@ied.co',
    password=pwd, rol='AdminTI', nivel_acceso=5, sede_id=1,
    first_name='Admin', last_name='TI'
)
rector = UsuarioORM.objects.create_user(
    username='rector@ied.co', email='rector@ied.co',
    password=pwd, rol='Rector', nivel_acceso=4, sede_id=1,
    first_name='Rector', last_name='SedeNorte'
)
coordinador = UsuarioORM.objects.create_user(
    username='coordinador@ied.co', email='coordinador@ied.co',
    password=pwd, rol='Coordinador', nivel_acceso=3, sede_id=1,
    first_name='Coordinador', last_name='Convivencia'
)
docente = UsuarioORM.objects.create_user(
    username='docente@ied.co', email='docente@ied.co',
    password=pwd, rol='Docente', nivel_acceso=2, sede_id=1,
    first_name='Docente', last_name='Principal'
)
carlito = UsuarioORM.objects.create_user(
    username='carlito@ied.co', email='carlito@ied.co',
    password=pwd, rol='Docente', nivel_acceso=2, sede_id=1,
    first_name='Carlo', last_name='Ancelotti'
)
estudiante = UsuarioORM.objects.create_user(
    username='est@ied.co', email='est@ied.co',
    password=pwd, rol='Estudiante', nivel_acceso=1, sede_id=1,
    first_name='Estudiante', last_name='Demo'
)
estudiante2 = UsuarioORM.objects.create_user(
    username='est2@ied.co', email='est2@ied.co',
    password=pwd, rol='Estudiante', nivel_acceso=1, sede_id=1,
    first_name='Maria', last_name='Lopez'
)
padre = UsuarioORM.objects.create_user(
    username='padre@mail.com', email='padre@mail.com',
    password=pwd, rol='Padre', nivel_acceso=1, sede_id=1,
    first_name='Padre', last_name='Familia'
)

ahora = datetime.now(tz=timezone.utc)

GrupoAsignacionORM.objects.create(
    docente_id=docente.pk, estudiante_id=estudiante.pk,
    nombre_estudiante='Estudiante Demo',
    confirmado_en=ahora, vigente_hasta=ahora + timedelta(days=15),
    activo=True, novedad_pendiente=False,
)
GrupoAsignacionORM.objects.create(
    docente_id=docente.pk, estudiante_id=estudiante2.pk,
    nombre_estudiante='Maria Lopez',
    confirmado_en=ahora, vigente_hasta=ahora + timedelta(days=15),
    activo=True, novedad_pendiente=False,
)

a1 = AlertaORM.objects.create(
    modulo='MOD-01', estado='activa', nivel_riesgo='critico',
    descripcion='Estudiante presenta conducta suicida segun reporte de orientacion.',
    estudiante_id=estudiante.pk, docente_id=docente.pk,
    fecha_incidente=ahora - timedelta(hours=12),
    estado_nna='riesgo_inminente',
    registro_acciones='Se contacto a orientacion y se informo a coordinacion.',
    testigos_evidencias='Orientadora escolar - Reporte escrito',
    checklist_sed={'descripcion': 'Completa', 'fecha_incidente': str((ahora - timedelta(hours=12)).isoformat()), 'estado_nna': 'riesgo_inminente'}
)
a2 = AlertaORM.objects.create(
    modulo='MOD-02', estado='activa', nivel_riesgo='alto',
    descripcion='Estudiante sufrio caida en patio de recreo.',
    estudiante_id=estudiante.pk, docente_id=docente.pk,
    fecha_incidente=ahora - timedelta(hours=48),
    estado_nna='alterado',
)
a3 = AlertaORM.objects.create(
    modulo='MOD-05', estado='en_seguimiento', nivel_riesgo='medio',
    descripcion='Inasistencias reiteradas sin justificacion.',
    estudiante_id=estudiante.pk, docente_id=docente.pk,
)
AlertaORM.objects.create(
    modulo='MOD-04', estado='cerrada', nivel_riesgo='medio',
    descripcion='Bajo rendimiento - caso cerrado.',
    estudiante_id=estudiante2.pk, docente_id=docente.pk,
)

SeguimientoORM.objects.create(
    alerta_id=a3.pk, actor_id=docente.pk,
    tipo_intervencion='Llamada telefonica',
    observaciones='Se contacto al acudiente. Se compromete a justificar.',
)

VinculoPadreEstudianteORM.objects.create(
    padre_id=padre.pk, estudiante_id=estudiante.pk,
    vinculado_en=ahora - timedelta(days=20), activo=True,
)

LogAuditoriaORM.objects.create(
    actor_correo=admin.email, evento='DOCENTE_CREADO',
    detalle={'docente_id': docente.pk},
)
LogAuditoriaORM.objects.create(
    actor_correo='system', evento='ALERTA_ESCALADA',
    detalle={'alerta_id': a1.pk, 'estudiante_id': estudiante.pk, 'nivel_riesgo': 'critico'},
    timestamp=ahora - timedelta(hours=6),
)

DatoAcademicoORM.objects.create(
    estudiante_id=estudiante.pk, nombre='Estudiante Demo',
    asignatura='Matematicas', nota=0.0,
    num_matriculas=1, docente_id=docente.pk,
)
DatoAcademicoORM.objects.create(
    estudiante_id=estudiante.pk, nombre='Estudiante Demo',
    asignatura='Sociales', nota=4.0,
    num_matriculas=1, docente_id=docente.pk,
)

ImportacionLogORM.objects.create(
    tipo='carga_masiva', archivo='estudiantes_2026.csv',
    actor_id=admin.pk,
    resultado={'registros': 200, 'alertas_generadas': 3, 'exito': True},
    estado='exitoso',
)
ImportacionLogORM.objects.create(
    tipo='delta_csv', archivo='novedades_mayo.csv',
    actor_id=rector.pk,
    resultado={'registros': 25, 'exito': True},
    estado='exitoso',
)

print('=== USUARIOS CREADOS ===')
for u in UsuarioORM.objects.all():
    print(f'  {u.rol:15s} | {u.email:25s} | password: {pwd}')
print(f'\nCarlo Ancelotti ID: {carlito.pk}  (asignalo en el CSV con docente_id={carlito.pk})')
print(f'Alertas: {AlertaORM.objects.count()}')
print(f'Estudiantes: {UsuarioORM.objects.filter(rol="Estudiante").count()}')
print(f'Grupos: {GrupoAsignacionORM.objects.count()}')
