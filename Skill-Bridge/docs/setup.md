# Setup

## Local development

1. Create and activate a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies.

```powershell
pip install -r requirements.txt
```

3. Copy the environment template.

```powershell
copy .env.example .env
```

4. Apply migrations and seed demo data.

```powershell
python manage.py migrate
python manage.py seed_demo_data
```

5. Start the server.

```powershell
python manage.py runserver
```

## Environment variables

| Variable | Purpose | Default |
| --- | --- | --- |
| `DEBUG` | Django debug mode | `True` |
| `SECRET_KEY` | Django signing key | development-only fallback; replace before deployment |
| `ALLOWED_HOSTS` | Comma-separated hosts | localhost, 127.0.0.1, testserver |
| `DB_ENGINE` | `sqlite` or `postgresql` | `sqlite` |
| `SQLITE_NAME` | SQLite database filename | `db.sqlite3` |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL connection | local defaults |
| `GEMINI_API_KEY` | Google Gemini API key | empty |
| `AI_ENABLED` | Allow Gemini when a key exists | `False` in `.env.example` |
| `AI_TIMEOUT_SECONDS` | Gemini request timeout | `12` |
| `REDIS_URL` | Redis cache URL | empty, uses local memory cache |
| `CELERY_BROKER_URL` | Celery broker | `memory://` |
| `CELERY_RESULT_BACKEND` | Celery result backend | `cache+memory://` |
| `EMAIL_BACKEND` | Email backend | console |
| `JWT_ACCESS_MINUTES` | Access token lifetime | `60` |
| `JWT_REFRESH_DAYS` | Refresh token lifetime | `7` |
| `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS` | HTTPS enforcement | `False`, `0` |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | Secure cookies | `False` locally; enable behind HTTPS |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD` | HSTS scope | `False` |
| `SECURE_REFERRER_POLICY` | Referrer header policy | `same-origin` |
| `USE_SECURE_PROXY_SSL_HEADER` | Trust `X-Forwarded-Proto` from a proxy | `False` |

Never commit `.env`. The key is read only by the server; the browser receives only a boolean indicating whether AI is enabled.

## PostgreSQL switch

Set `DB_ENGINE=postgresql` and provide the DB variables. Create the database and role before running migrations.

## Docker

```powershell
copy .env.example .env
docker compose up --build
docker compose exec web python manage.py seed_demo_data
```

Compose overrides the database environment to use the `db` service and configures Redis URLs for the web and Celery containers. Static files are collected on web startup.

## Tests and checks

```powershell
python manage.py check
python manage.py test --noinput -v 1
```

AI calls are disabled automatically when the test runner is used. The test suite uses Django's SQLite test database regardless of the configured production database.
