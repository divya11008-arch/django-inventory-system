#!/usr/bin/env bash
# Render Build Script for Django Inventory Management System
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Create or sync Admin / Staff user if passwords are provided via Render Environment Variables
if [ -n "${ADMIN_PASSWORD}" ] || [ -n "${DJANGO_SUPERUSER_PASSWORD}" ] || [ -n "${STAFF_PASSWORD}" ]; then
    python manage.py ensure_admin
fi

# Optionally seed sample data on deploy if POPULATE_SAMPLE_DATA=True
if [ "${POPULATE_SAMPLE_DATA}" = "True" ] || [ "${POPULATE_SAMPLE_DATA}" = "true" ]; then
    python manage.py populate_sample_data
fi
