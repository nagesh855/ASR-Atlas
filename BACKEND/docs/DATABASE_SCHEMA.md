# ASR ATLAS Database Schema

## Overview

PostgreSQL/PostGIS database for ASR ATLAS. SQLAlchemy 2.0 declarative models use UUID
primary keys. Geometry is stored in WGS84 EPSG:4326 for API interoperability and
mobile GPS compatibility. Spatial analysis that requires projected meters should use
an appropriate projected CRS in queries, not change the stored CRS.

## Core entities

| Entity | Purpose |
| --- | --- |
| users / roles / permissions / role_permissions | User identity, role and permission assignments |
| jurisdictions / mandals / gram_panchayats / habitations | Administrative hierarchy |
| roads / buildings / structures | Spatial infrastructure inventory |
| departments / grants / works | Departmental work and grant ownership |
| contractors / officers / agreements / sanctions | Work contracting and sanction records |
| work_progress | Physical progress only |
| bills / certified_payments | Financial records only |
| inspections / inspection_images | Field inspection and captured images |
| ai_comparisons / review_decisions | Backend-provided AI categories and human review |
| notifications / audit_logs | Notifications and audit trail |
| device_registrations / sync_records | Mobile device and duplicate-safe synchronization |
| user_settings | Current-user application settings |
| field_location_updates | Live field location history with EPSG:4326 points |
| weekly_camera_captures | One live-camera capture per work/week |
| water_jjm_assets | Water/JJM asset inventory with optional work/hierarchy links |

## Relationships

- A user has one role.
- Roles and permissions have a many-to-many relationship through role_permissions.
- A jurisdiction can have a parent jurisdiction.
- A mandal belongs to a jurisdiction.
- Gram Panchayats belong to Mandals.
- Habitations belong to Gram Panchayats.
- Works belong to Mandal and optionally Gram Panchayat/Habitation.
- Works belong to Department and optionally Grant/assigned Officer.
- Agreements connect Works and Contractors.
- Sanctions belong to Works.
- WorkProgress belongs to Work and has one row per work/date.
- Bills belong to Works; CertifiedPayments belong to Bills.
- Inspections belong to Works and Users.
- InspectionImages belong to Inspections.
- AIComparisons belong to Inspections and reference previous/current images.
- ReviewDecisions belong to Inspections and optionally AIComparisons and Users.
- Inspection review_status tracks pending_review, accepted, returned.
- Resubmissions self-reference the returned parent inspection.
- Notifications belong to Users.
- AuditLogs optionally reference an actor User.
- DeviceRegistrations belong to Users.
- SyncRecords optionally belong to Users and use UUID request identifiers.
- UserSettings belong to Users and have a unique `(user_id, key)`.
- FieldLocationUpdates belong to Users/Works and store GPS points and device timestamps.
- WeeklyCameraCaptures belong to Users/Works and have a unique `(work_id, week_start)`.
- WaterJJMAssets optionally link to Mandals, Gram Panchayats, Habitations and Works.

## Spatial data

Geometry columns use EPSG:4326:

- jurisdictions / mandals / gram_panchayats: MULTIPOLYGON
- habitations / buildings / structures / works / inspections / inspection_images:
  POINT
- roads: LINESTRING
- field_location_updates / weekly_camera_captures / water_jjm_assets: POINT

GeoAlchemy2 creates spatial indexes for geometry columns. The initial migration
creates PostGIS and these spatial indexes.

## Financial versus physical progress

`work_progress` stores physical progress percentages and 100% completion separately.
`bills` and `certified_payments` store financial records. `handover_status` remains
separate on `works`. No financial field is inferred from physical progress.

## Soft deletion

Reference and operational entities use `deleted_at` where appropriate. Audit logs
are append-only and do not use soft deletion.

## Constraints

- UUID primary keys throughout
- Unique work codes, agreement numbers, sanction numbers, bill numbers,
  payment references, usernames, emails, mobile numbers, and device UUIDs
- WorkProgress unique `(work_id, progress_date)`
- Progress percent range 0–100
- AI result category is restricted to:
  `visible_progress`, `no_visible_change`, `possible_damage`, `cannot_compare`
- Sync status is restricted to:
  `pending`, `processing`, `synced`, `failed`
- Sync request UUID is unique for duplicate prevention
- User setting `(user_id, key)` is unique.
- Weekly camera `(work_id, week_start)` is unique.
- Water/JJM code is unique.
- Review decision return_reason is mandatory for returned decisions.
- Review correction_deadline is mandatory for returned decisions.
- Review decisions are append-only.

## 11 Mandals

The schema does not hardcode a mandal count or names. The 11 ITDA Paderu mandals
must be loaded as reference data through a controlled seed/import process.

## Initial migration

The initial Alembic migration creates:

- PostGIS extension
- all normalized tables
- foreign keys
- unique constraints
- check constraints
- timestamps
- geometry columns
- spatial indexes
- operational indexes

Run `alembic upgrade head` after `scripts/init_database.py`.

## Phase 10

All migrations through 0007 must be applied:

- 0001 initial database
- 0002 authentication
- 0003 GIS import
- 0004 work/finance
- 0005 inspection sync
- 0006 AI comparison
- 0007 review workflow
