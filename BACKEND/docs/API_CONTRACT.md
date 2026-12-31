# ASR ATLAS API Contract

Base path:

```text
/api/v1
```

Authentication:

```text
Authorization: Bearer <access_token>
```

All endpoints except health/login/refresh/password-reset are protected by backend
permissions and jurisdiction dependencies.

## Authentication

| Method | Path | Purpose |
| --- | --- | --- |
| POST | /auth/login | Username/email login |
| POST | /auth/refresh | Rotate refresh token |
| POST | /auth/logout | Revoke refresh token |
| GET | /auth/me | Current user/profile |
| POST | /auth/password-reset/request | Generic reset request |
| POST | /auth/password-reset/confirm | Confirm reset |

## Users and Roles

| Method | Path |
| --- | --- |
| POST | /users |
| GET | /users |
| GET | /users/{id} |
| PUT | /users/{id} |
| GET | /roles |
| GET | /permissions |

## GIS and Reference

| Method | Path |
| --- | --- |
| GET | /mandals |
| GET | /gram-panchayats |
| GET | /habitations |
| GET | /roads |
| GET | /structures |
| POST | /gis/import |
| GET | /gis/import/{import_id} |
| POST | /gis/layers |
| POST | /gis/spatial-query |
| POST | /gis/export |
| POST | /gis/nearest-road |
| POST | /gis/connectivity |

## Works and Finance

| Method | Path |
| --- | --- |
| POST/GET | /works |
| GET/PUT/DELETE | /works/{id} |
| POST/GET | /works/{id}/progress |
| POST/GET | /works/{id}/extensions |
| POST/GET | /works/{id}/bottlenecks |
| POST/GET | /works/{id}/actions |
| POST/GET | /contractors |
| GET/PUT/DELETE | /contractors/{id} |
| POST/GET | /officers |
| GET/PUT/DELETE | /officers/{id} |
| POST/GET | /finance/sanctions |
| PUT/DELETE | /finance/sanctions/{id} |
| POST/GET | /finance/agreements |
| PUT/DELETE | /finance/agreements/{id} |
| POST/GET | /finance/bills |
| PUT/DELETE | /finance/bills/{id} |
| POST/GET | /finance/payments |
| POST/GET | /finance/claims |
| PUT/DELETE | /finance/claims/{id} |
| GET | /finance/summary/{work_id} |

## Inspections and Sync

| Method | Path |
| --- | --- |
| POST | /inspections multipart metadata_json/file |
| GET | /inspections |
| GET | /inspections/{id} |
| GET | /inspections/history |
| POST | /inspections/sync |
| POST | /devices/register |
| GET | /sync/status |

## AI

| Method | Path |
| --- | --- |
| POST | /ai/compare |
| GET | /ai/results |
| GET | /ai/history |
| POST | /ai/image-validation |
| GET | /ai/image/{key} |

## Reviews and Notifications

| Method | Path |
| --- | --- |
| GET | /reviews |
| GET | /reviews/{inspection_id} |
| POST | /reviews/{inspection_id}/accept |
| POST | /reviews/{inspection_id}/return |
| GET | /reviews/history |
| GET | /notifications |
| POST | /notifications/read |

## Assistant

| Method | Path |
| --- | --- |
| POST | /assistant/session |

## Sidebar Feature APIs

| Method | Path | Purpose |
| --- | --- | --- |
| GET/POST | /departments | Department reference CRUD |
| GET/PUT/DELETE | /departments/{id} | Department detail/update/soft delete |
| GET/POST | /water-jjm | Water/JJM asset inventory |
| GET/PUT/DELETE | /water-jjm/{asset_id} | Water/JJM asset detail/update/soft delete |
| POST | /tracking/live | Authenticated live field location |
| GET | /tracking/history | Jurisdiction-filtered location history |
| POST | /weekly-camera/capture | Live-camera weekly capture |
| GET | /weekly-camera/history | Jurisdiction-filtered weekly captures |
| POST | /reports/work/{work_id} | Queue work report |
| POST | /reports/financial/{work_id} | Queue financial report |
| POST | /reports/inspection/{inspection_id} | Queue inspection report |
| GET | /reports/status/{task_id} | Celery report status |
| GET | /audit-logs | Jurisdiction-filtered audit history |
| GET/PUT | /settings | Current-user settings list/upsert |
| POST | /data-import | Generic GIS import alias |
| GET | /habitations/unconnected | Suspected/no-road and no-linked-work habitations |
| GET | /habitations/doli | Doli-status habitations |

All sidebar routes remain protected by backend permissions and jurisdiction checks.
The `/data-import` alias uses the existing GIS import service and requires `gis.import`.
| POST | /assistant/query |

## WebSockets

| Path | Authentication |
| --- | --- |
| /ws/events?token=<access_token> | Access JWT |
| /ws/assistant/{session_id}?token=<voice_session_token> | Voice session JWT |

## Error Responses

FastAPI HTTP errors use:

```json
{"detail":"user-safe error message"}
```

Validation errors use FastAPI/Pydantic 422 response structure.

## Compatibility

Frontend API contract compatibility must be verified against OpenAPI generated from
the running backend. The separate frontend repository currently contains only a
foundation/API-contract placeholder and does not implement endpoint integration.
