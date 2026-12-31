# Phase 6 Field Inspection and Offline Synchronization

## Submission

Direct submission:

```text
POST /api/v1/inspections
multipart/form-data:
  metadata_json
  file
```

Offline synchronization:

```text
POST /api/v1/inspections/sync
application/json
```

The sync payload contains the inspection metadata and a base64 JPEG/PNG image.

## Idempotency

Each client generates a UUID inspection UUID. The server:

- stores the UUID uniquely
- stores a SHA-256 payload hash
- returns duplicate for identical repeated submissions
- returns conflict for a different payload with the same UUID
- never silently overwrites existing inspection data

The sync record request UUID is the inspection UUID.

## Timestamps

- `device_timestamp` preserves the original mobile device timestamp.
- `server_receipt_at` records server receipt separately.
- `inspection_date` is set to the device timestamp for new inspections.

## Sync Status

Sync records support:

- pending
- processing
- synced
- failed

Retrying the same UUID and identical payload:

- retries a failed sync
- returns duplicate if already synchronized
- returns processing for an active processing record
- returns conflict if the payload hash differs

## Image Validation

Images must:

- be JPEG or PNG
- be valid Pillow-readable image data
- have a valid filename extension
- be no larger than 20 MB
- have positive dimensions
- match the provided SHA-256 checksum when checksum is provided

The server stores images in `INSPECTION_STORAGE_DIR` as local private files for
Phase 6. Production deployment should replace this with private object storage.

## Device Registration

`POST /api/v1/devices/register` registers a device UUID to the authenticated user.

Inspection submission requires:

- a registered device UUID
- device UUID owned by the authenticated user
- payload user ID matching authenticated user

## Jurisdiction

Field Engineer:

- assigned work or responsible officer work only

Other roles:

- district/mandal/Gram Panchayat/habitation scope

Super Admin:

- system-wide access

## Server Receipt

The server returns:

- inspection UUID
- synchronization status
- inspection ID when created
- sync record ID
- server receipt timestamp
- clear message
- conflict flag
