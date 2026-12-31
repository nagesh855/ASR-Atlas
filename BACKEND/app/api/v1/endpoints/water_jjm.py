from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import WaterJJMAsset, Work
from app.schemas.sidebar import WaterJJMCreate, WaterJJMResponse, WaterJJMUpdate
from app.security.authorization import AuthenticatedUser, require_permission
from app.security.gis_scope import allowed_scope_ids
from app.security.work_scope import work_in_scope

router = APIRouter()


def _scope_allowed(db: Session, current_user, item: WaterJJMAsset) -> bool:
    if current_user.role.code == "super_admin":
        return True
    scope = allowed_scope_ids(db, current_user)
    return (
        (item.mandal_id is not None and item.mandal_id in scope["mandal"])
        or (
            item.gram_panchayat_id is not None
            and item.gram_panchayat_id in scope["gram_panchayat"]
        )
        or (
            item.habitation_id is not None
            and item.habitation_id in scope["habitation"]
        )
    )


def _validate_scope(db: Session, current_user, data) -> None:
    if current_user.role.code == "super_admin":
        return
    scope = allowed_scope_ids(db, current_user)
    target_ids = {
        "mandal": data.mandal_id,
        "gram_panchayat": data.gram_panchayat_id,
        "habitation": data.habitation_id,
    }
    target_allowed = any(
        target_id is not None and target_id in scope[scope_type]
        for scope_type, target_id in target_ids.items()
    )
    work_allowed = True
    if data.work_id is not None:
        work = db.get(Work, data.work_id)
        work_allowed = bool(work and work_in_scope(db, current_user, work))
    if not target_allowed and not (data.work_id is not None and work_allowed):
        raise HTTPException(status_code=403, detail="Water/JJM asset outside jurisdiction")
    if data.work_id is not None and not work_allowed:
        raise HTTPException(status_code=403, detail="Work outside jurisdiction")


@router.get("", response_model=list[WaterJJMResponse])
def list_assets(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("water_jjm.read"))],
) -> list[WaterJJMResponse]:
    items = db.scalars(
        select(WaterJJMAsset).where(WaterJJMAsset.deleted_at.is_(None))
    )
    return [
        WaterJJMResponse.model_validate(item, from_attributes=True)
        for item in items
        if _scope_allowed(db, current.user, item)
    ]


@router.post("", response_model=WaterJJMResponse)
def create_asset(
    data: WaterJJMCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("water_jjm.update"))],
) -> WaterJJMResponse:
    _validate_scope(db, current.user, data)
    values = data.model_dump(exclude={"latitude", "longitude"})
    item = WaterJJMAsset(**values)
    if data.latitude is not None and data.longitude is not None:
        item.geom = f"SRID=4326;POINT({data.longitude} {data.latitude})"
    db.add(item)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Water/JJM code exists") from exc
    db.refresh(item)
    return WaterJJMResponse.model_validate(item, from_attributes=True)


@router.put("/{asset_id}", response_model=WaterJJMResponse)
def update_asset(
    asset_id: UUID,
    data: WaterJJMUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("water_jjm.update"))],
) -> WaterJJMResponse:
    item = db.get(WaterJJMAsset, asset_id)
    if item is None or item.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Water/JJM asset not found")
    if not _scope_allowed(db, current.user, item):
        raise HTTPException(status_code=403, detail="Asset outside jurisdiction")
    values = data.model_dump(exclude_unset=True, exclude={"latitude", "longitude"})
    merged = {
        "mandal_id": values.get("mandal_id", item.mandal_id),
        "gram_panchayat_id": values.get("gram_panchayat_id", item.gram_panchayat_id),
        "habitation_id": values.get("habitation_id", item.habitation_id),
        "work_id": values.get("work_id", item.work_id),
    }
    _validate_scope(db, current.user, type("Merged", (), merged)())
    for key, value in values.items():
        setattr(item, key, value)
    if data.latitude is not None and data.longitude is not None:
        item.geom = f"SRID=4326;POINT({data.longitude} {data.latitude})"
    db.commit()
    db.refresh(item)
    return WaterJJMResponse.model_validate(item, from_attributes=True)


@router.get("/{asset_id}", response_model=WaterJJMResponse)
def get_asset(
    asset_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("water_jjm.read"))],
) -> WaterJJMResponse:
    item = db.get(WaterJJMAsset, asset_id)
    if item is None or item.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Water/JJM asset not found")
    if not _scope_allowed(db, current.user, item):
        raise HTTPException(status_code=403, detail="Asset outside jurisdiction")
    return WaterJJMResponse.model_validate(item, from_attributes=True)


@router.delete("/{asset_id}", status_code=204)
def delete_asset(
    asset_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("water_jjm.update"))],
) -> None:
    item = db.get(WaterJJMAsset, asset_id)
    if item is None or item.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Water/JJM asset not found")
    if not _scope_allowed(db, current.user, item):
        raise HTTPException(status_code=403, detail="Asset outside jurisdiction")
    item.deleted_at = datetime.now(UTC)
    db.commit()
