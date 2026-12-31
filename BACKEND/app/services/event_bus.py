import asyncio
import json
from collections import defaultdict
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from fastapi import WebSocket
from fastapi.websockets import WebSocketDisconnect

from app.config import get_settings
from app.security.gis_scope import allowed_scope_ids

try:
    from redis.exceptions import RedisError
except ImportError:
    class RedisError(Exception):
        pass


def _json(value: Any) -> str:
    return json.dumps(value, default=str)


@dataclass(eq=False)
class Connection:
    websocket: WebSocket
    user_id: UUID
    role_code: str
    officer_id: UUID | None
    scope: dict[str, set[UUID]]


class ConnectionManager:
    def __init__(self) -> None:
        self.connections: set[Connection] = set()

    async def connect(self, connection: Connection) -> None:
        self.connections.add(connection)

    async def disconnect(self, connection: Connection) -> None:
        self.connections.discard(connection)

    def _allowed(self, connection: Connection, event: dict) -> bool:
        if event.get("type") in {"notification", "sync_status", "inspection_status"} and event.get("user_id"):
            try:
                return UUID(str(event["user_id"])) == connection.user_id
            except (ValueError, AttributeError):
                return False
        if connection.role_code == "super_admin":
            return True
        if connection.role_code == "field_engineer":
            if event.get("assigned_officer_id"):
                try:
                    if UUID(str(event["assigned_officer_id"])) == connection.officer_id:
                        return True
                except (ValueError, AttributeError):
                    return False
            responsible = event.get("responsible_officer_ids", [])
            return connection.officer_id is not None and str(connection.officer_id) in {
                str(value) for value in responsible
            }
        scope = connection.scope
        mandal_id = event.get("mandal_id")
        gp_id = event.get("gram_panchayat_id")
        habitation_id = event.get("habitation_id")
        try:
            return (
                (mandal_id and UUID(str(mandal_id)) in scope["mandal"])
                or (gp_id and UUID(str(gp_id)) in scope["gram_panchayat"])
                or (habitation_id and UUID(str(habitation_id)) in scope["habitation"])
            )
        except (ValueError, AttributeError):
            return False

    async def broadcast(self, event: dict) -> None:
        dead = []
        for connection in list(self.connections):
            if not self._allowed(connection, event):
                continue
            try:
                await connection.websocket.send_text(_json(event))
            except (WebSocketDisconnect, RuntimeError):
                dead.append(connection)
        for connection in dead:
            await self.disconnect(connection)


class EventBus:
    def __init__(self) -> None:
        self.manager = ConnectionManager()
        self.redis = None
        self.pubsub = None
        self.listener_task = None
        self.loop = None

    async def start(self) -> None:
        self.loop = asyncio.get_running_loop()
        settings = get_settings()
        try:
            import redis.asyncio as redis_async
            self.redis = redis_async.from_url(settings.redis_url)
            await self.redis.ping()
            self.pubsub = self.redis.pubsub()
            await self.pubsub.subscribe(settings.redis_channel)
            self.listener_task = asyncio.create_task(self._listen())
        except (ImportError, OSError, RuntimeError, RedisError):
            self.redis = None
            self.pubsub = None

    async def stop(self) -> None:
        if self.listener_task:
            self.listener_task.cancel()
        if self.pubsub:
            await self.pubsub.close()
        if self.redis:
            await self.redis.aclose()

    async def _listen(self) -> None:
        while True:
            try:
                async for message in self.pubsub.listen():
                    if message["type"] != "message":
                        continue
                    try:
                        event = json.loads(message["data"])
                        await self.manager.broadcast(event)
                    except (json.JSONDecodeError, TypeError):
                        continue
            except (RedisError, OSError, RuntimeError):
                await asyncio.sleep(1)
                try:
                    settings = get_settings()
                    import redis.asyncio as redis_async
                    self.redis = redis_async.from_url(settings.redis_url)
                    await self.redis.ping()
                    self.pubsub = self.redis.pubsub()
                    await self.pubsub.subscribe(settings.redis_channel)
                except (ImportError, OSError, RuntimeError, RedisError):
                    await asyncio.sleep(4)

    async def publish(self, event: dict) -> None:
        settings = get_settings()
        if self.redis:
            try:
                await self.redis.publish(settings.redis_channel, _json(event))
            except (RedisError, OSError, RuntimeError):
                self.redis = None
                await self.manager.broadcast(event)
        else:
            await self.manager.broadcast(event)


event_bus = EventBus()


def publish_event(event: dict) -> None:
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(event_bus.publish(event))
    except RuntimeError:
        if event_bus.loop:
            event_bus.loop.call_soon_threadsafe(
                event_bus.loop.create_task,
                event_bus.publish(event),
            )
            return
        try:
            from redis import Redis
            settings = get_settings()
            Redis.from_url(settings.redis_url).publish(settings.redis_channel, _json(event))
        except (ImportError, OSError, RuntimeError, RedisError):
            return
