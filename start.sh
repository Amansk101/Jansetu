#!/bin/sh
set -eu

python manage.py migrate --no-input

if [ -n "${COLLECTOR_USERNAME:-}" ] && [ -n "${COLLECTOR_PASSWORD:-}" ]; then
  python manage.py create_collector
else
  echo "Skipped create_collector: set COLLECTOR_USERNAME and COLLECTOR_PASSWORD to create the admin account."
fi

if [ "${SEED_HACKATHON_DEMO:-false}" = "true" ]; then
  python manage.py seed_demo_data
fi

exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-10000}" --workers 2 --timeout 120
