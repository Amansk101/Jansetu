#!/usr/bin/env bash
# JanSutra AI — build script used by Render (runs once per deploy).
set -o errexit

# Install Tesseract only when running as root (e.g., Docker); Render's native
# Python build runs unprivileged, where process_document falls back gracefully.
if [ "$(id -u)" -eq 0 ] && command -v apt-get >/dev/null 2>&1; then
  apt-get update
  apt-get install -y --no-install-recommends tesseract-ocr
fi

pip install --upgrade pip
pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Create or refresh the single Administrator / District Collector account.
# Credentials come from the COLLECTOR_USERNAME / COLLECTOR_EMAIL / COLLECTOR_PASSWORD
# environment variables set in the Render dashboard — nothing is hardcoded here.
if [ -n "$COLLECTOR_USERNAME" ] && [ -n "$COLLECTOR_PASSWORD" ]; then
  python manage.py create_collector
else
  echo "Skipped create_collector: set COLLECTOR_USERNAME and COLLECTOR_PASSWORD to create the admin account."
fi

# The Render Blueprint opts into rebuilding only the clearly synthetic demo
# citizen accounts and their sample evidence on each deploy.
if [ "${SEED_HACKATHON_DEMO:-false}" = "true" ]; then
  python manage.py seed_demo_data
fi
