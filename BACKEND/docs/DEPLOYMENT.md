# Production Deployment

## Required Services

- PostgreSQL/PostGIS
- Redis
- FastAPI API
- Celery worker
- Nginx
- Private S3-compatible object storage
- SMTP

## Production Compose

```powershell
docker compose -f docker-compose.prod.yml config
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d
```

The production Compose file creates:

- postgis/postgis
- redis
- API
- Celery worker
- Nginx TLS proxy

## TLS

Place:

```text
nginx/certs/fullchain.pem
nginx/certs/privkey.pem
```

The Nginx config redirects HTTP to HTTPS and uses TLS 1.2/1.3.

For real production, use certificates issued by an approved certificate authority.
Do not commit private keys.

## Migrations

Before starting API:

```powershell
docker compose -f docker-compose.prod.yml run --rm api alembic upgrade head
```

For first deployment:

```powershell
docker compose -f docker-compose.prod.yml run --rm api python scripts/init_database.py
docker compose -f docker-compose.prod.yml run --rm api alembic upgrade head
docker compose -f docker-compose.prod.yml run --rm api python scripts/bootstrap_security.py
```

## Secrets

Set through Docker secrets or a secret manager:

- POSTGRES_PASSWORD
- JWT_SECRET_KEY
- S3_ACCESS_KEY
- S3_SECRET_KEY
- SMTP_PASSWORD
- GEMINI_API_KEY
- GEMINI_LIVE_API_KEY

Never commit `.env` or real credentials.

## Backups

```powershell
py -3.14 scripts\backup_restore.py backup --database-url "<url>" --file backups\asr-atlas.dump
py -3.14 scripts\backup_restore.py restore --database-url "<test-url>" --file backups\asr-atlas.dump
```

Backups must be encrypted and tested regularly.

## Readiness

Production readiness requires:

- Docker daemon/Compose validation
- real PostgreSQL/PostGIS migration
- Redis live connection
- Celery worker execution
- Nginx TLS certificate
- HTTPS browser test
- full test suite
- backup/restore test
- secret scan
- frontend API compatibility
- official source-data reconciliation
