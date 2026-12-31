# Environment Setup

## Development

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -e ".[test,realtime]"
Copy-Item .env.example .env
```

Start PostgreSQL/PostGIS:

```powershell
docker compose up -d postgres
```

Start Redis:

```powershell
docker run --name asr-redis -p 6379:6379 redis:7-alpine
```

Initialize:

```powershell
.venv\Scripts\python scripts\init_database.py
.venv\Scripts\alembic upgrade head
.venv\Scripts\python scripts\bootstrap_security.py
```

Run API:

```powershell
.venv\Scripts\uvicorn app.main:app --reload
```

Run Celery:

```powershell
.venv\Scripts\celery -A app.workers.celery_app.celery_app worker --loglevel=INFO
```

## Required Environment Groups

- PostgreSQL
- JWT/auth
- CORS
- SMTP
- S3/private storage
- Redis/Celery
- Gemini Vision
- Gemini Live
- inspection storage

## Secret Rules

- Never commit `.env`.
- Never put real API keys in `.env.example`.
- Production secrets must come from Docker secrets or a secret manager.
- `JWT_SECRET_KEY` must be random and long.
- `GEMINI_LIVE_APPROVED=false` unless written approval exists.
- `GEMINI_APPROVED=false` unless written approval exists.
