# Phase 9 Realtime, Celery and Voice Assistant

## WebSockets

Events WebSocket:

```text
WS /ws/events?token=<access_token>
```

The access JWT is validated. The connection receives:

- inspection_status
- work_progress
- review_decision
- notification
- sync_status
- ai_comparison
- field_location
- weekly_camera

Events are filtered by:

- exact user ID for notifications/sync/inspection_status
- Super Admin system-wide access
- Field Engineer assigned/responsible officer work
- district/mandal/Gram Panchayat/habitation scope

Heartbeat:

```json
{"type":"ping"}
```

Response:

```json
{"type":"pong","timestamp":"..."}
```

## Redis

`REDIS_URL` enables Redis pub/sub. When unavailable, the process-local connection manager
is used.

`REDIS_CHANNEL` defines the broadcast channel.

Redis listener reconnects after Redis errors. When Redis is unavailable, local
connection-manager broadcasting remains active. A synchronous Celery/worker
publisher uses Redis directly when no application event loop exists.

## Celery

Install:

```powershell
py -3.14 -m pip install -e ".[realtime]"
```

Tasks:

- gis_process
- image_process
- ai_compare
- notification
- report_generate
- retry_failed

Tasks use retry backoff and maximum retries.

## Gemini Live

Gemini Live is disabled unless:

```text
GEMINI_LIVE_APPROVED=true
GEMINI_LIVE_API_KEY=<approved key>
GEMINI_LIVE_WS_URL=<approved websocket URL>
```

`GEMINI_LIVE_WS_URL` is a full WebSocket URL. `{api_key}` is replaced by the configured key.

Do not commit real credentials.

## Voice Session

```text
POST /api/v1/assistant/session
POST /api/v1/assistant/query
WS   /ws/assistant/{session_id}?token=<voice_session_token>
```

The voice session JWT:

- expires
- contains user ID
- contains role
- contains language
- contains session UUID
- has type voice_session

The assistant retrieves authorized backend information only.

Fallback responses are returned when the question is unavailable or unauthorized.

The assistant never makes official financial or inspection approval decisions.

Binary voice audio forwarding is disabled until authorized live context retrieval
and transcript-to-authorized-service routing are implemented. Text assistant queries
support English, Telugu, and Hindi fallback/authorized answer templates.
