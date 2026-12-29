#!/usr/bin/env bash
# JanSutra AI — build script used by Render (runs once per deploy).
set -o errexit

# OCR is part of the hosted demo: install the Tesseract binary as well as
# pytesseract (the Python wrapper declared in requirements.txt).
apt-get update
apt-get install -y --no-install-recommends tesseract-ocr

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
