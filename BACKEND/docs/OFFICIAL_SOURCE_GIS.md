# Supplied ASR source GIS data

The Atlas can display records from the KML and workbook files supplied for the
ASR district. Import them as source records; they are not verified project
progress or a live field-data feed. Re-import after receiving an updated file.

## Input files

Place these files in `BACKEND/data/source`:

- `ASR_Mandal_Boundaries.kml`
- `ASR_Village_Boundaries.kml`
- `ITDA Paderu Atlas.kml`
- `ITDA Paderu Atlas (12) (1) (1).kml`
- `ASR_Mandal_GP_Habitation_Assets_Roads.xlsx`

Both atlas KML files are retained as separate revisions. The frontend revision
selector switches between them. The workbook with embedded photos and the
handbook PDF are not imported. Photos are not extracted or served; workbook
records and their source fields are imported without image content. Keep source
files local and do not commit them to the repository.

## Import

Run these commands from PowerShell, substituting a secure bootstrap password:

```powershell
Set-Location .\BACKEND
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
Copy-Item .env.example .env
# Edit .env with the PostgreSQL/PostGIS connection and a strong JWT secret.
docker compose up -d postgres
.\.venv\Scripts\python.exe scripts\init_database.py
.\.venv\Scripts\alembic.exe upgrade head
$env:BOOTSTRAP_ADMIN_USERNAME = "superadmin"
$env:BOOTSTRAP_ADMIN_EMAIL = "admin@example.local"
$env:BOOTSTRAP_ADMIN_PASSWORD = "replace-with-a-secure-password"
.\.venv\Scripts\python.exe scripts\bootstrap_security.py
.\.venv\Scripts\python.exe scripts\import_official_sources.py
```

The importer defaults to `data\source`; pass `--source-dir <path>` to use a
different directory. It records source file hashes, filenames, KML folder paths
or workbook sheet/row, source fields, geometries, hierarchy links, and quality
flags. Re-running an unchanged file hash skips that file. Out-of-boundary and
no-road-candidate records remain labeled for field verification; these labels
are not confirmations.

Start the backend:

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

## Frontend

In another PowerShell window:

```powershell
Set-Location .\FRONTEND\asr-atlas-frontend
Copy-Item .env.example .env.local
# Set VITE_API_BASE_URL=http://localhost:8000/api/v1 in .env.local.
npm run dev:web
```

Sign in with the bootstrapped account. The authenticated Atlas requests the
boundaries, workbook, and selected atlas revision through the GIS API. The GIS
API requires the user's `gis.read` permission and returns at most 20,000 records
per source group. Other application screens are not made live by this Atlas
import; their frontend integrations and any field-device synchronization must
be configured separately.

## Data freshness and verification

This is a file-based snapshot. It does not poll external systems, synchronize
field devices, or automatically detect revised source files. Import each new
release and use the source filename/hash and source path to identify its
provenance. Review records marked for field verification before treating them
as operational facts.
