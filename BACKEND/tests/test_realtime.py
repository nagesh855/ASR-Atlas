from datetime import UTC, datetime
import asyncio
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security.voice_tokens import (
    create_voice_session_token,
    decode_voice_session_token,
)
from app.services.event_bus import Connection, ConnectionManager, EventBus


def test_voice_session_token() -> None:
    token, session_id, expires = create_voice_session_token(
        uuid4(),
        role_code="field_engineer",
        language="te",
    )
    payload = decode_voice_session_token(token)
    assert payload["session_id"] == str(session_id)
    assert payload["language"] == "te"
    assert payload["role"] == "field_engineer"
    assert expires > datetime.now(UTC)


def test_event_bus_local_fallback() -> None:
    bus = EventBus()
    assert bus.redis is None
    assert bus.manager.connections == set()


def test_redis_unavailable_fallback() -> None:
    bus = EventBus()
    asyncio.run(bus.start())
    assert bus.redis is None


def test_websocket_auth_rejected() -> None:
    client = TestClient(app)
    with client.websocket_connect("/ws/events?token=invalid") as websocket:
        message = websocket.receive_json()
        assert message["type"] == "error"


def test_connection_filter_scope() -> None:
    manager = ConnectionManager()
    connection = Connection(
        websocket=None,
        user_id=uuid4(),
        role_code="district_officer",
        officer_id=None,
        scope={
            "district": set(),
            "mandal": {uuid4()},
            "gram_panchayat": set(),
            "habitation": set(),
        },
    )
    mandal_id = next(iter(connection.scope["mandal"]))
    assert manager._allowed(connection, {"type": "work_progress", "mandal_id": str(mandal_id)})
    assert not manager._allowed(connection, {"type": "work_progress", "mandal_id": str(uuid4())})
    assert not manager._allowed(connection, {"type": "work_progress", "mandal_id": "invalid"})


def test_celery_tasks_registered() -> None:
    from app.workers.celery_app import celery_app
    from app.workers.tasks import ai_compare, gis_process, image_process, notification, report_generate, retry_failed
    assert celery_app is not None
    assert all(
        task is not None
        for task in [gis_process, image_process, ai_compare, notification, report_generate, retry_failed]
    )


def test_assistant_language_fallback() -> None:
    from app.services.assistant import AssistantService
    service = AssistantService.__new__(AssistantService)
    assert "చెల్లుబాటు" in service._fallback("te", "work_uuid")
    assert "वैध" in service._fallback("hi", "inspection_uuid")
