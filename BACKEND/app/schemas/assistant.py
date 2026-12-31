from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class VoiceSessionRequest(BaseModel):
    language: str = Field(pattern="^(en|te|hi)$")


class VoiceSessionResponse(BaseModel):
    session_id: UUID
    session_token: str
    expires_at: datetime
    language: str
    live_enabled: bool


class AssistantQueryRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    language: str = Field(default="en", pattern="^(en|te|hi)$")


class AssistantQueryResponse(BaseModel):
    answer: str
    source: str
    work_id: UUID | None = None
    inspection_id: UUID | None = None
