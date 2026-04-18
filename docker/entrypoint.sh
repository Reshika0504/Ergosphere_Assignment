#!/bin/sh
set -e

cd /app/backend

python manage.py migrate --noinput
python manage.py collectstatic --noinput

exec gunicorn book_platform.wsgi:application --bind 0.0.0.0:${PORT:-10000} --workers 2 --threads 4 --timeout 120
