release: python manage.py collectstatic --noinput && python manage.py migrate --noinput
web: gunicorn config.wsgi --bind 0.0.0.0:$PORT --workers 4 --timeout 120 --access-logfile -
