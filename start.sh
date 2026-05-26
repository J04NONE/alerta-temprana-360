#!/bin/bash
python manage.py migrate --noinput || echo "WARNING: migrate failed, check DATABASE_URL"
python manage.py collectstatic --noinput --ignore=input.css || true
exec gunicorn config.wsgi --bind 0.0.0.0:$PORT --workers 4 --timeout 120 --access-logfile -
