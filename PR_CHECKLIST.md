# Checklist para evitar errores en PRs

## Antes de abrir un PR

```bash
# 1. Mergear main primero
git fetch origin main
git merge origin/main
# o: git rebase origin/main

# 2. Verificar que no hayan quedado marcadores de merge conflict
grep -rn "<<<<<<<\|=======\|>>>>>>>" .github/workflows/ci.yml at360/ tests/ --include="*.py"

# 3. Verificar sintaxis de archivos Python modificados
git diff --name-only --diff-filter=M --relative HEAD | grep '\.py$' | while IFS= read -r f; do
  if [ -f "$f" ]; then
    python -c "compile(open('$f').read(), '$f', 'exec')" || echo "⚠️ ERROR de sintaxis en $f"
  fi
done
```

## Reglas de oro para el CI

### Domain tests (sin Django)
```yaml
# ✅ SIEMPRE ruta explícita al módulo
python -m unittest tests.hu03.test_confirmacion_grupo -v

# ❌ NUNCA discover sobre directorios con tests mixtos
python -m unittest discover -s tests/hu03 -v
```

### Integration tests (con Django)
```yaml
# ✅ Ruta explícita al archivo .py
python manage.py test tests.hu16.test_notificaciones_api --verbosity=2

# ❌ Evitar ruta al directorio
python manage.py test tests.hu16 --verbosity=2
```

## Archivos que más conflictos generan

| Archivo | Qué evitar |
|---|---|
| `.github/workflows/ci.yml` | Agregar steps sin orden |
| `at360/adapters/web/views.py` | Importaciones duplicadas |
| `at360/adapters/web/urls.py` | paths() sin orden |
| `templates/components/sidebar.html` | Items del menú |
| `tests/hu08/test_log_validacion.py` | Merge conflicts mal resueltos |

## Si hay conflictos al mergear

```bash
# Resolver con editor
git merge origin/main
# Editar archivos con conflictos, luego:
git add .
git commit

# SIEMPRE verificar antes de pushear:
python -c "compile(open('archivo_con_conflicto.py').read(), 'archivo_con_conflicto.py', 'exec')"
```
