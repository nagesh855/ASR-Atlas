from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import User
from app.db.session import get_sessionmaker
from app.security.gis_scope import allowed_scope_ids
from app.security.tokens import decode_token
from app.security.voice_tokens import decode_voice_session_token
from app.services.assistant import AssistantService
from app.services.event_bus import Connection, event_bus

ws_router = APIRouter()


def _authenticate(token: str, db: Session):
    payload = decode_token(token, "access")
    user = db.get(User, UUID(payload["sub"]))
    if user is None or user.deleted_at is not None or not user.is_active:
        raise ValueError("Inactive user")
    return user


@ws_router.websocket("/ws/events")
async def events(websocket: WebSocket, token: str) -> None:
    await websocket.accept()
    db = get_sessionmaker()()
    try:
        user = _authenticate(token, db)
        scope = allowed_scope_ids(db, user)
        connection = Connection(
            websocket=websocket,
            user_id=user.id,
            role_code=user.role.code,
            officer_id=user.officer.id if user.officer else None,
            scope=scope,
        )
        await event_bus.manager.connect(connection)
        await websocket.send_json({"type":"connected","timestamp":datetime.now(UTC).isoformat()})
        while True:
            message = await websocket.receive_json()
            if message.get("type") == "ping":
                await websocket.send_json({"type":"pong","timestamp":datetime.now(UTC).isoformat()})
    except ValueError as exc:
        await websocket.send_json({"type":"error","message":str(exc)})
        await websocket.close(code=1008)
    except WebSocketDisconnect:
        pass
    finally:
        if "connection" in locals():
            await event_bus.manager.disconnect(connection)
        db.close()


@ws_router.websocket("/ws/assistant/{session_id}")
async def assistant_live(websocket: WebSocket, session_id: UUID, token: str) -> None:
    await websocket.accept()
    try:
        payload = decode_voice_session_token(token)
        if UUID(payload["session_id"]) != session_id:
            await websocket.send_json({"type": "error", "message": "Session mismatch"})
            await websocket.close(code=1008)
            return
        settings = get_settings()
        if (
            not settings.gemini_live_approved
            or not settings.gemini_live_api_key
            or not settings.gemini_live_ws_url
        ):
            await websocket.send_json({"type": "error", "message": "Gemini Live is not approved/configured"})
            await websocket.close(code=1008)
            return
        import json
        import websockets
        url = settings.gemini_live_ws_url.replace("{api_key}", settings.gemini_live_api_key)
        async with websockets.connect(url) as upstream:
            while True:
                data = await websocket.receive()
                if "text" in data:
                    text = data["text"]
                    try:
                        message = json.loads(text)
                        if message.get("type") == "text" and message.get("text"):
                            db = get_sessionmaker()()
                            try:
                                user = db.get(User, UUID(payload["sub"]))
                                if user is None or user.deleted_at is not None or not user.is_active:
                                    raise ValueError("User unavailable")
                                from app.security.authorization import AuthenticatedUser
                                current = AuthenticatedUser(
                                    user=user,
                                    role_code=user.role.code,
                                    permissions={
                                        permission.code for permission in user.role.permissions
                                    },
                                )
                                result = AssistantService(db).query(
                                    current.user,
                                    message["text"],
                                    payload.get("language", "en"),
                                )
                                text = json.dumps({
                                    "client_content": {
                                        "turns": [{
                                            "role": "user",
                                            "parts": [{"text": result["answer"]}],
                                        }],
                                        "turn_complete": True,
                                    }
                                })
                            finally:
                                db.close()
                    except (json.JSONDecodeError, ValueError, KeyError):
                        pass
                    await upstream.send(text)
                elif "bytes" in data:
                    await websocket.send_json({
                        "type": "error",
                        "message": "Binary voice audio is disabled until authorized live context retrieval is implemented",
                    })
                    await websocket.close(code=1008)
                    return
                else:
                    break
                upstream_data = await upstream.recv()
                if isinstance(upstream_data, str):
                    await websocket.send_text(upstream_data)
                else:
                    await websocket.send_bytes(upstream_data)
    except ValueError as exc:
        await websocket.send_json({"type":"error","message":str(exc)})
        await websocket.close(code=1008)
    except (WebSocketDisconnect, OSError):
        pass
