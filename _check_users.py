"""Script efimero para validar usuarios sembrados en Neon prod."""
import django
django.setup()
from at360.adapters.db.usuarios.models import UsuarioORM
from collections import Counter

print("=" * 60)
print(f"TOTAL USUARIOS EN NEON PROD: {UsuarioORM.objects.count()}")
print("=" * 60)

print("\nPor nivel_acceso:")
niveles = Counter(UsuarioORM.objects.values_list("nivel_acceso", flat=True))
for nivel in sorted(niveles.keys(), key=lambda x: (x is None, x)):
    print(f"  nivel {nivel}: {niveles[nivel]}")

print("\nPor rol:")
roles = Counter(UsuarioORM.objects.values_list("rol", flat=True))
for rol in sorted(roles.keys(), key=lambda x: (x is None, str(x))):
    print(f"  {rol}: {roles[rol]}")

print("\nSamples por rol (primeros 2 de cada uno):")
for rol in ["AdminTI", "Rector", "Coordinador", "Docente", "Estudiante", "Padre"]:
    users = list(UsuarioORM.objects.filter(rol=rol).values(
        "id", "email", "first_name", "last_name", "nivel_acceso", "is_active"
    )[:2])
    if not users:
        print(f"  [{rol}] <NINGUNO>")
        continue
    print(f"  [{rol}]")
    for u in users:
        active = "active" if u["is_active"] else "INACTIVE"
        nombre = f"{u['first_name'] or ''} {u['last_name'] or ''}".strip() or "(sin nombre)"
        print(f"    id={u['id']} email={u['email']} nivel={u['nivel_acceso']} {active} | {nombre}")
