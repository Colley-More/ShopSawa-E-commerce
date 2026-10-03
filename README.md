# Django E-commerce (M-PESA) Scaffold

This is a minimal Django scaffold for an e-commerce site using M-PESA (Daraja) integration.

Setup (Windows):

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -U pip
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Deploying to Vercel
-------------------

Vercel detects this Django project from `manage.py` and `ecommerce/wsgi.py`. Import the GitHub repository `Colley-More/ShopSawa-E-commerce` in Vercel and leave the Root Directory set to the repository root. Vercel collects and serves static assets from `STATIC_ROOT` during the build.

For a no-cost MySQL-compatible option, create a **TiDB Cloud Starter** instance and stay within its free quota (currently 5 GiB row storage, 5 GiB columnar storage, and 50 million request units/month). Starter requires TLS and uses port `4000`; usage beyond the included quota is restricted unless you explicitly increase the spending limit.

Configure these Vercel environment variables for Production (and Preview if needed):

```text
DJANGO_SECRET_KEY=<a-long-random-secret>
DEBUG=False
DB_ENGINE=django.db.backends.mysql
DB_NAME=test
DB_USER=<TiDB-generated username including its instance prefix>
DB_PASSWORD=<TiDB connection password>
DB_HOST=<TiDB Cloud Starter host>
DB_PORT=4000
DB_SSL_MODE=VERIFY_IDENTITY
```

Copy the host, generated username, and password from TiDB Cloud's **Connect** dialog. Never commit production credentials or `.env` files. Vercel deployment hostnames are allowed automatically. For a custom domain, add its hostname to `ALLOWED_HOSTS` and its HTTPS origin (for example, `https://shop.example.com`) to `CSRF_TRUSTED_ORIGINS`.

After creating the database and setting the Vercel Production variables, install the Vercel CLI, link this local project, and pull the Production variables before applying database migrations:

```bash
npm install --global vercel
vercel login
vercel link
vercel env pull .env.local --environment=production
python manage.py migrate --noinput
```

The Vercel function filesystem is ephemeral, so SQLite and uploaded media cannot be used as persistent production storage. Product images bundled in `Images/` are collected as static assets; configure external object storage before relying on runtime image uploads.

Notes:
- Fill `payments/daraja.py` with your Daraja credentials (CONSUMER_KEY, CONSUMER_SECRET, SHORTCODE, PASSKEY, CALLBACK_URL).

Preparing to push to GitHub
--------------------------
When you're ready to push this project to GitHub, follow these steps from the repository root:

```powershell
git init
git add .
git commit -m "Initial Django e-commerce scaffold with M-PESA integration"
git branch -M main
git remote add origin https://github.com/your-username/your-repo.git
git push -u origin main
```

Before pushing, ensure you:
- Do not commit secrets: fill `.env.example` then add your real secrets to a local `.env` file (excluded by `.gitignore`).
- Add necessary GitHub repository Secrets (Settings → Secrets) such as:
	- `DJANGO_SECRET_KEY`
	- `DARJA_CONSUMER_KEY`, `DARJA_CONSUMER_SECRET`, `DARJA_SHORTCODE`, `DARJA_PASSKEY`, `CALLBACK_URL`
	- `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` if different for production

Continuous integration
----------------------
- A basic CI workflow is included at `.github/workflows/ci.yml`. It runs migrations and `manage.py test` on pushes and pull requests. Add `DJANGO_SECRET_KEY` in the repository secrets to enable the workflow.

- The callback updates `Order.status` to `paid` when `ResultCode` is 0, or `failed` otherwise.

Running Celery + Redis (local)
------------------------------
- Install Redis locally (Windows users can use WSL, Docker, or a Redis installer) or run via Docker:

```powershell
docker run -p 6379:6379 -d redis:7
```

- Start a Celery worker:

```powershell
.venv\Scripts\activate
celery -A ecommerce worker --loglevel=info
```

- You can enqueue verification tasks from Django shell or views:

```python
from payments.tasks import verify_payment
verify_payment.delay(order_id)
```

Seeding sample data
-------------------
- To create sample products for development, run the Django management command:

```powershell
cd ecommerce_site
python manage.py seed_data
```

This will create a few example products (headphones, smartwatch, sneakers, smartphone, backpack).

Querying STK push status manually
--------------------------------
- There is a staff-only endpoint to query Daraja for a specific order: `/payments/query/<order_id>/`.
- This calls Daraja's STK push query using the order's `mpesa_checkout_id` and will attempt to persist any returned receipt/amount/date fields.
- You can also run the Celery verification task to query an order asynchronously:

```python
from payments.tasks import verify_payment
verify_payment.delay(order_id)

Using MySQL with XAMPP (local)
-----------------------------
Using MySQL with XAMPP (local)
-----------------------------

1. Start MySQL in the XAMPP Control Panel (host `127.0.0.1`, port `3306`).
2. Create a database (for example `ecommerce_db`). You can use phpMyAdmin shipped with XAMPP.
3. From the project root copy the env template and edit it:

```powershell
cd ecommerce_site
Copy-Item .env.example .env
# Edit .env and set DB_ENGINE, DB_NAME, DB_USER, DB_PASSWORD
```

Set these values in `.env`:

```text
DB_ENGINE=django.db.backends.mysql
DB_NAME=ecommerce_db
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=127.0.0.1
DB_PORT=3306
```

4. Install `mysqlclient`. On Windows you may need Visual C++ build tools. If installing fails, use WSL or Docker (example Docker command below).

```powershell
# inside your virtualenv
pip install -r requirements.txt
```

If you prefer Docker for MySQL:

```powershell
docker run --name ecommerce-mysql -e MYSQL_ROOT_PASSWORD=your_mysql_password -e MYSQL_DATABASE=ecommerce_db -p 3306:3306 -d mysql:8
```

5. Run migrations against MySQL and seed sample data:

```powershell
cd ecommerce_site
.venv\Scripts\activate
python manage.py makemigrations
python manage.py migrate
python manage.py seed_data
```

Troubleshooting notes:
- If `mysqlclient` fails to build on Windows, install the "Build Tools for Visual Studio" C++ workload or use the prebuilt wheel for your Python version.
- If migrations show missing tables, ensure the `.env` is present and `DB_ENGINE` is set to `django.db.backends.mysql` before running `migrate`.
python manage.py makemigrations
python manage.py migrate
```

```
