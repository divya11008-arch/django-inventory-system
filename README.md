# Django Inventory Management System (BCA Project)

A full-stack, production-ready **Inventory Management System** built with **Django 5.0**, **Bootstrap 5**, **Chart.js**, and **PostgreSQL / MySQL / SQLite**. Designed for managing products, categories, suppliers, purchases, sales invoices, real-time stock quantities, low-stock alerts, audit transaction logs, and analytical reports.

---

## 1. Technology Stack

- **Backend:** Python 3.11+, Django 5.0 (MVT Architecture, Django ORM), Gunicorn
- **Database:**
  - **Production (Render):** PostgreSQL via `DATABASE_URL` (`dj-database-url` + `psycopg2-binary`)
  - **Local Development:** MySQL 8 (`PyMySQL`) or SQLite
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons, Chart.js 4+
- **Static Files:** WhiteNoise (`CompressedManifestStaticFilesStorage`)
- **Security:** PBKDF2 Password Hashing, CSRF Protection, HTTPS/Proxy SSL Headers, Role-Based Access Control (RBAC)

---

## 2. Core Features

- **Role-Based Access Control (RBAC):** Admin (full access, user management, settings, order cancellation) & Staff (billing, purchases, stock viewing, reports).
- **Dynamic Dashboard:** 8 KPI summary cards, 4 Chart.js charts (Monthly Sales, Purchase vs Sales, Inventory by Category, Stock Movement), and live alert feeds.
- **Product, Category & Supplier CRUD:** Unique SKU validation, safe deletion guards, vendor profiles, and supplier purchase histories.
- **Purchases & Sales Billing:** Dynamic multi-row item forms, atomic stock updates, negative-stock prevention, printable PO & tax invoices, and safe cancellation reversals.
- **Stock Control & Alerts:** Real-time low-stock and out-of-stock notification dropdown, manual stock adjustments, and immutable transaction audit logs.
- **Reports & Exports:** Inventory Valuation, Gross Profit Summary (Revenue &minus; COGS), Purchases, Sales, Stock Movement, and Supplier Performance reports with print views and CSV downloads.

---

## 3. Local Development Setup (Windows)

```powershell
# 1. Navigate to project directory
cd C:\Users\adity\Downloads\Divya_inventry_system

# 2. Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create .env from template
copy .env.example .env

# 5. Run database migrations
python manage.py migrate

# 6. Create an Admin user (or seed demo data using env vars)
python manage.py createsuperuser

# 7. Run development server
python manage.py runserver
```

Visit **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)** in your browser.

### Optional: Seed Demo Data Locally
Set `ADMIN_PASSWORD` and `STAFF_PASSWORD` in your environment (or `.env`) and run:
```powershell
python manage.py populate_sample_data
```

---

## 4. Production Deployment on Render

This repository is pre-configured for one-click Blueprint or manual deployment on **Render** using `render.yaml`, `build.sh`, `Procfile`, Gunicorn, WhiteNoise, and PostgreSQL.

### Option A: Deploy via Render Blueprint (`render.yaml`)
1. Push this repository to GitHub (`main` branch).
2. Log in to [Render](https://dashboard.render.com/) and click **New +** &rarr; **Blueprint**.
3. Connect your GitHub repository. Render automatically detects `render.yaml` and provisions:
   - PostgreSQL Database (`inventory-db`)
   - Python Web Service (`django-inventory-system`)
4. Review and click **Apply**.

### Option B: Manual Web Service Setup on Render
1. Create a **PostgreSQL** instance on Render and copy its **Internal Database URL**.
2. Create a **Web Service** linked to your GitHub repo:
   - **Runtime:** Python 3
   - **Build Command:** `./build.sh`
   - **Start Command:** `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120`
3. Configure the following **Environment Variables** in Render:
   - `DATABASE_URL`: *(Your Render PostgreSQL Internal Database URL)*
   - `SECRET_KEY`: *(Strong random secret string)*
   - `DEBUG`: `False`
   - `PYTHON_VERSION`: `3.11.9`
   - `ALLOWED_HOSTS`: `.onrender.com`
   - `POPULATE_SAMPLE_DATA`: `True` *(Optional: set to `True` only if you want sample catalog data seeded on deploy, alongside `ADMIN_PASSWORD` and `STAFF_PASSWORD`)*

### Creating Your First Admin Account on Render
If you didn't enable `POPULATE_SAMPLE_DATA`, open the **Render Shell** for your web service (or run via one-off job) and execute:
```bash
python manage.py createsuperuser
```

---

## 5. Testing

Run the automated Django test suite:
```powershell
python manage.py test inventory
```

---

## 6. Pushing Future Updates

```powershell
git add .
git commit -m "Describe your update"
git push origin main
```
Render will automatically rebuild and redeploy on every push to `main`.
