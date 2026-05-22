#!/usr/bin/env bash
# Wrapper para el Cron Job de Railway: aplica migraciones pendientes antes
# de ejecutar el comando, garantizando que la DB esté al día en cada corrida.
set -e

python manage.py migrate --noinput
python manage.py check_escalamientos
