#!/bin/bash
set -e
python manage.py migrate --noinput
python manage.py collectstatic --noinput --ignore=input.css
exec gunicorn config.wsgi --bind 0.0.0.0:$PORT --workers 4 --timeout 120 --access-logfile -
