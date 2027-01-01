# ASR ATLAS Backend Foundation

Complete fresh backend foundation containing:

- FastAPI Phase 1 application/configuration
- PostgreSQL/PostGIS Phase 2 database architecture
- SQLAlchemy 2.0 declarative models
- Alembic migrations
- Pydantic settings
- health endpoints
- authentication and authorization APIs
- work and financial management APIs
- field inspection and offline synchronization APIs
- AI image comparison APIs
- review and approval workflow APIs
- realtime WebSockets, Celery/Redis workers and voice assistant
- JWT access/refresh-token security
- RBAC, permission and jurisdiction dependencies
- password reset workflow
- database tests
- sidebar feature APIs for departments, Water/JJM, live tracking, weekly camera,
  reports, audit logs, settings, data import, unconnected/Doli habitations

## Scope

This folder contains a runnable FastAPI backend through Phase 9. It does not contain
dashboard screens or frontend code.

## Production Files

- Dockerfile
- docker-compose.prod.yml
- nginx/nginx.conf
- nginx/conf.d/default.conf
- docs/API_CONTRACT.md
- docs/DEPLOYMENT.md
- docs/ENVIRONMENT_SETUP.md
- docs/TEST_REPORT.md
- scripts/backup_restore.py
- scripts/secret_scan.py

## Setup

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -e ".[test]"
Copy-Item .env.example .env
```

## Supplied ASR source GIS data

For the source KML/workbook import, follow [docs/OFFICIAL_SOURCE_GIS.md](docs/OFFICIAL_SOURCE_GIS.md).
The Atlas displays an imported source snapshot; it is not a live field-data feed.

Start PostgreSQL/PostGIS:

```powershell
docker compose up -d postgres
docker compose ps
```

Initialize PostGIS and migrate:

```powershell
.venv\Scripts\python scripts\init_database.py
.venv\Scripts\alembic upgrade head
.venv\Scripts\uvicorn app.main:app --reload
```

Bootstrap roles, permissions, and initial Super Admin:

```powershell
$env:BOOTSTRAP_ADMIN_USERNAME="superadmin"
$env:BOOTSTRAP_ADMIN_EMAIL="superadmin@example.local"
$env:BOOTSTRAP_ADMIN_PASSWORD="change-this-bootstrap-password"
.venv\Scripts\python scripts\bootstrap_security.py
```

## Commands

```powershell
.venv\Scripts\alembic current
.venv\Scripts\alembic upgrade head
.venv\Scripts\alembic downgrade -1
.venv\Scripts\pytest
```

## Sidebar feature routes

```text
GET/POST /api/v1/departments
GET/POST /api/v1/water-jjm
POST /api/v1/tracking/live
GET /api/v1/tracking/history
POST /api/v1/weekly-camera/capture
GET /api/v1/weekly-camera/history
POST /api/v1/reports/work/{work_id}
POST /api/v1/reports/financial/{work_id}
POST /api/v1/reports/inspection/{inspection_id}
GET /api/v1/reports/status/{task_id}
GET /api/v1/audit-logs
GET/PUT /api/v1/settings
POST /api/v1/data-import
GET /api/v1/habitations/unconnected
GET /api/v1/habitations/doli
```

Health endpoints:

```text
GET /api/v1/health
GET /api/v1/health/database
GET /api/v1/health/postgis
```

Authentication endpoints:

```text
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
GET  /api/v1/auth/me
POST /api/v1/auth/password-reset/request
POST /api/v1/auth/password-reset/confirm
POST /api/v1/users
GET  /api/v1/users
GET  /api/v1/users/{id}
PUT  /api/v1/users/{id}
GET  /api/v1/roles
GET  /api/v1/permissions
```

Inspection and sync endpoints:

```text
POST /api/v1/inspections
GET  /api/v1/inspections
GET  /api/v1/inspections/{id}
GET  /api/v1/inspections/history
POST /api/v1/inspections/sync
POST /api/v1/devices/register
GET  /api/v1/sync/status
```

AI comparison endpoints:

```text
POST /api/v1/ai/compare
GET  /api/v1/ai/results?inspection_id=<uuid>
GET  /api/v1/ai/history
POST /api/v1/ai/image-validation
```

Review and notification endpoints:

```text
GET  /api/v1/reviews
GET  /api/v1/reviews/{id}
POST /api/v1/reviews/{id}/accept
POST /api/v1/reviews/{id}/return
GET  /api/v1/reviews/history
GET  /api/v1/notifications
POST /api/v1/notifications/read
```

Realtime and assistant endpoints:

```text
WS   /ws/events?token=<access_token>
POST /api/v1/assistant/session
POST /api/v1/assistant/query
WS   /ws/assistant/{session_id}?token=<voice_session_token>
```

Celery worker:

```powershell
celery -A app.workers.celery_app.celery_app worker --loglevel=INFO
```

Work and finance endpoints:

```text
POST /api/v1/works
GET  /api/v1/works
GET  /api/v1/works/{id}
PUT  /api/v1/works/{id}
DELETE /api/v1/works/{id}
POST /api/v1/works/{id}/progress
POST /api/v1/works/{id}/extensions
POST /api/v1/works/{id}/bottlenecks
POST /api/v1/works/{id}/actions
POST /api/v1/contractors
GET  /api/v1/contractors
POST /api/v1/officers
GET  /api/v1/officers
POST /api/v1/finance/sanctions
POST /api/v1/finance/agreements
POST /api/v1/finance/bills
PUT  /api/v1/finance/bills/{id}
POST /api/v1/finance/payments
POST /api/v1/finance/claims
GET  /api/v1/finance/summary/{work_id}
```

The initial migration creates PostGIS, all normalized tables, foreign keys, indexes,
unique constraints, soft-delete timestamps, and spatial geometry columns.

The 0002 migration adds password fields, failed-login lock fields, jurisdiction
assignments, refresh tokens, and password reset tokens.

The 0004 migration adds net passed amounts, certified bill status, uncertified claims,
responsible officers, work extensions, bottlenecks, action deadlines, and financial
check constraints.

The 0005 migration adds client inspection UUIDs, device timestamps, server receipt
timestamps, payload hashes, sync status, device information, image metadata, and
offline sync attempt fields.

The 0006 migration adds AI provider/model timestamps, baseline flags, perceptual hashes,
 viewpoint match fields, image hashes, and inspection gap fields.

 The 0007 migration adds inspection review status, resubmission linkage, correction
 deadline, immutable review decision inspection linkage, return reason, reviewer comments,
 and review workflow constraints.

## Environment

Use `.env.example` as the template. Never commit `.env` or credentials.
