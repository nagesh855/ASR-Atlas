from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.config import get_settings
from app.api.ws import ws_router
from app.services.event_bus import event_bus
from app.middleware.rate_limit import GlobalRateLimitMiddleware


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="ASR ATLAS Backend",
        description="ASR ATLAS realtime, workers, AI voice, review and sidebar feature backend",
        version="0.9.1",
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(GlobalRateLimitMiddleware, limit=120, window_seconds=60)
    application.include_router(api_router, prefix="/api/v1")
    application.include_router(ws_router)
    application.router.on_startup.append(event_bus.start)
    application.router.on_shutdown.append(event_bus.stop)
    return application


app = create_app()
