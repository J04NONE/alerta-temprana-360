#!/usr/bin/env bash
# check_pr.sh — Validaciones pre-push para evitar errores comunes en PRs
# Uso: bash scripts/check_pr.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

HAS_ERROR=0

echo "==> 1. Buscando marcadores de merge conflict sin resolver..."
CONFLICT_FILES=$(grep -rn "^<<<<<<<\|^>>>>>>>" --include="*.py" --include="*.yml" --include="*.yaml" --include="*.html" --include="*.js" at360/ tests/ config/ templates/ static/ 2>/dev/null || true)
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
echo "==> 3. Verificando que NO haya 'discover' en directorios con tests Django..."
DISCOVER_DIRS=$(grep -oP "discover -s tests/hu\d{2}" .github/workflows/ci.yml | grep -oP "tests/hu\d{2}" || true)
HAS_BAD=0
for dir in $DISCOVER_DIRS; do
  if grep -qr "from django\|from rest_framework" "$dir/" 2>/dev/null; then
    echo "  ERROR: $dir tiene tests Django pero usa 'discover' en domain-tests"
    grep -n "$dir" .github/workflows/ci.yml
    HAS_BAD=1
  fi
done
if [ "$HAS_BAD" -eq 1 ]; then
  HAS_ERROR=1
else
  echo "  OK"
fi

echo ""
echo "==> 4. Verificando que las rutas de directorio en CI tengan __init__.py..."
DIR_ROUTES=$(grep -oP "tests/hu\d{2}(?!/)" .github/workflows/ci.yml | sort -u || true)
HAS_BAD=0
for dir in $DIR_ROUTES; do
  if [ ! -f "$dir/__init__.py" ]; then
    echo "  ERROR: $dir se usa como ruta en CI pero no tiene __init__.py"
    grep -n "$dir" .github/workflows/ci.yml
    HAS_BAD=1
  fi
done
if [ "$HAS_BAD" -eq 1 ]; then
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
