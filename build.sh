#!/usr/bin/env bash
# Render Build Script for Django Inventory Management System
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Optionally seed sample data on first deploy if POPULATE_SAMPLE_DATA=True
if [ "${POPULATE_SAMPLE_DATA}" = "True" ] || [ "${POPULATE_SAMPLE_DATA}" = "true" ]; then
    python manage.py populate_sample_data
fi
