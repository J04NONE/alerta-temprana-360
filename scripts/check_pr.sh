#!/usr/bin/env bash
# check_pr.sh — Validaciones pre-push para evitar errores comunes en PRs
# Uso: bash scripts/check_pr.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

HAS_ERROR=0

echo "==> 1. Buscando marcadores de merge conflict sin resolver..."
CONFLICT_FILES=$(grep -rn "<<<<<<<\|=======\|>>>>>>>" --include="*.py" --include="*.yml" --include="*.yaml" --include="*.html" --include="*.js" .github/ at360/ tests/ config/ templates/ static/ 2>/dev/null || true)
if [ -n "$CONFLICT_FILES" ]; then
  echo "ERROR: Se encontraron marcadores de merge conflict:"
  echo "$CONFLICT_FILES"
  HAS_ERROR=1
else
  echo "  OK"
fi

echo ""
echo "==> 2. Verificando sintaxis Python en archivos modificados..."
MODIFIED_PY=$(git diff --name-only --diff-filter=M HEAD -- "*.py" 2>/dev/null || true)
if [ -z "$MODIFIED_PY" ]; then
  MODIFIED_PY=$(git diff --name-only --cached -- "*.py" 2>/dev/null || true)
fi
for f in $MODIFIED_PY; do
  if [ -f "$f" ]; then
    if python3 -c "compile(open('$f').read(), '$f', 'exec')" 2>/dev/null; then
      echo "  OK $f"
    else
      echo "  ERROR de sintaxis en $f:"
      python3 -c "compile(open('$f').read(), '$f', 'exec')" 2>&1 || true
      HAS_ERROR=1
    fi
  fi
done

echo ""
echo "==> 3. Verificando que NO haya 'discover' en domain-tests (CI)..." 
if grep -q "unittest discover" .github/workflows/ci.yml 2>/dev/null; then
  echo "  ERROR: CI.yml contiene 'unittest discover' en domain-tests. Usar ruta explicita."
  grep -n "discover" .github/workflows/ci.yml
  HAS_ERROR=1
else
  echo "  OK"
fi

echo ""
echo "==> 4. Verificando rutas de integration-tests (deben ser explicitas)..."
BAD_ROUTES=$(grep -n "python manage.py test tests\.hu[0-9][0-9]$" .github/workflows/ci.yml 2>/dev/null || true)
if [ -n "$BAD_ROUTES" ]; then
  echo "  ERROR: Rutas de directorio en integration-tests (cambiar a modulo explicito):"
  echo "$BAD_ROUTES"
  HAS_ERROR=1
else
  echo "  OK"
fi

echo ""
if [ "$HAS_ERROR" -eq 1 ]; then
  echo "==> ❌ Se encontraron errores. Revisalos antes de pushear."
  exit 1
else
  echo "==> ✅ Todo en orden. Podes pushear sin problemas."
fi
