import django, os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()
from at360.adapters.db.usuarios.models import UsuarioORM
from at360.adapters.db.alertas.models import AlertaORM
from at360.adapters.db.seguimientos.models import SeguimientoORM
from at360.adapters.db.vinculos.models import VinculoPadreEstudianteORM

print('=== DATOS DEMO ===')
print(f'AdminTI: {UsuarioORM.objects.filter(rol="AdminTI").count()}')
print(f'Docente: {UsuarioORM.objects.filter(rol="Docente").count()}')
print(f'Coordinador: {UsuarioORM.objects.filter(rol="Coordinador").count()}')
print(f'Rector: {UsuarioORM.objects.filter(rol="Rector").count()}')
print(f'Padre: {UsuarioORM.objects.filter(rol="Padre").count()}')
print(f'Estudiante: {UsuarioORM.objects.filter(rol="Estudiante").count()}')
print(f'Alertas activas: {AlertaORM.objects.filter(estado="activa").count()}')
print(f'Alertas validadas: {AlertaORM.objects.filter(estado="validada").count()}')
print(f'Seguimientos: {SeguimientoORM.objects.count()}')
print(f'Vinculos activos: {VinculoPadreEstudianteORM.objects.filter(activo=True).count()}')
