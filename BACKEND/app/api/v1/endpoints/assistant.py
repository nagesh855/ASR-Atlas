from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.config import get_settings
from app.schemas.assistant import (
    AssistantQueryRequest,
    AssistantQueryResponse,
    VoiceSessionRequest,
    VoiceSessionResponse,
)
from app.security.authorization import AuthenticatedUser, get_current_user
from app.security.voice_tokens import create_voice_session_token
from app.services.assistant import AssistantService

router = APIRouter()


@router.post("/session", response_model=VoiceSessionResponse)
def voice_session(
    data: VoiceSessionRequest,
    current: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> VoiceSessionResponse:
    token, session_id, expires = create_voice_session_token(
        current.user.id,
        role_code=current.role_code,
        language=data.language,
    )
    settings = get_settings()
    return VoiceSessionResponse(
        session_id=session_id,
        session_token=token,
        expires_at=expires,
        language=data.language,
        live_enabled=bool(
            settings.gemini_live_approved
            and settings.gemini_live_api_key
            and settings.gemini_live_ws_url
        ),
    )


@router.post("/query", response_model=AssistantQueryResponse)
def assistant_query(
    data: AssistantQueryRequest,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> AssistantQueryResponse:
    result = AssistantService(db).query(current.user, data.query, data.language)
    return AssistantQueryResponse.model_validate(result)
