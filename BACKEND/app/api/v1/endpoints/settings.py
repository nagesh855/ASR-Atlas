from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import UserSetting
from app.schemas.sidebar import SettingResponse, SettingUpsert
from app.security.authorization import AuthenticatedUser, get_current_user

router = APIRouter()


@router.get("", response_model=list[SettingResponse])
def list_settings(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> list[SettingResponse]:
    items = db.scalars(
        select(UserSetting).where(UserSetting.user_id == current.user.id)
    )
    return [SettingResponse.model_validate(item, from_attributes=True) for item in items]


@router.put("", response_model=SettingResponse)
def upsert_setting(
    data: SettingUpsert,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> SettingResponse:
    item = db.scalars(
        select(UserSetting).where(
            UserSetting.user_id == current.user.id,
            UserSetting.key == data.key,
        )
    ).first()
    if item is None:
        item = UserSetting(user_id=current.user.id, key=data.key, value=data.value)
        db.add(item)
    else:
        item.value = data.value
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Setting key conflict") from exc
    db.refresh(item)
    return SettingResponse.model_validate(item, from_attributes=True)
