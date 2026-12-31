from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import DeviceRegistration
from app.schemas.inspections import DeviceRegisterRequest, DeviceRegisterResponse
from app.security.authorization import AuthenticatedUser, require_permission

router = APIRouter()


@router.post("/register", response_model=DeviceRegisterResponse)
def register_device(
    data: DeviceRegisterRequest,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("devices.register"))],
) -> DeviceRegisterResponse:
    existing = db.scalars(
        select(DeviceRegistration).where(
            DeviceRegistration.device_uuid == data.device_uuid
        )
    ).first()
    if existing is not None:
        if existing.user_id != current.user.id:
            raise HTTPException(status_code=409, detail="Device UUID registered to another user")
        existing.platform = data.platform
        existing.device_name = data.device_name
        existing.push_token = data.push_token
        existing.device_info = data.device_info.model_dump()
        from datetime import UTC, datetime
        existing.last_seen_at = datetime.now(UTC)
        db.commit()
        db.refresh(existing)
        return DeviceRegisterResponse.model_validate(existing, from_attributes=True)
    from datetime import UTC, datetime
    device = DeviceRegistration(
        user_id=current.user.id,
        device_uuid=data.device_uuid,
        platform=data.platform,
        device_name=data.device_name,
        push_token=data.push_token,
        device_info=data.device_info.model_dump(),
        registered_at=datetime.now(UTC),
        last_seen_at=datetime.now(UTC),
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return DeviceRegisterResponse.model_validate(device, from_attributes=True)
