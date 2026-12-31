from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import DeviceRegistration, WeeklyCameraCapture, Work
from app.schemas.sidebar import WeeklyCameraResponse, WeeklyCameraSubmit
from app.security.authorization import AuthenticatedUser, require_permission
from app.security.inspection_validation import decode_and_validate_image
from app.security.work_scope import work_in_scope
from app.services.storage import get_storage
from app.services.event_bus import publish_event

router = APIRouter()


@router.post("/capture", response_model=WeeklyCameraResponse)
async def capture(
    metadata_json: Annotated[str, Form(...)],
    file: Annotated[UploadFile, File(...)],
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("weekly_camera.submit"))],
) -> WeeklyCameraResponse:
    try:
        metadata = WeeklyCameraSubmit.model_validate_json(metadata_json)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Invalid weekly camera metadata") from exc
    if metadata.user_id != current.user.id:
        raise HTTPException(status_code=403, detail="User ID mismatch")
    work = db.get(Work, metadata.work_id)
    if work is None or work.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Work not found")
    if not work_in_scope(db, current.user, work):
        raise HTTPException(status_code=403, detail="Work outside jurisdiction")
    device = db.scalars(
        select(DeviceRegistration).where(
            DeviceRegistration.device_uuid == metadata.device_uuid,
            DeviceRegistration.deleted_at.is_(None),
        )
    ).first()
    if device is None or device.user_id != current.user.id:
        raise HTTPException(status_code=403, detail="Device is not registered to this user")
    content = await file.read()
    checksum, size, width, height, image_format = decode_and_validate_image(
        content,
        mime_type=file.content_type or "application/octet-stream",
        filename=file.filename or "weekly.png",
        expected_checksum=metadata.image_checksum,
    )
    storage_uri = get_storage().put(content, suffix=image_format)
    item = WeeklyCameraCapture(
        work_id=work.id,
        user_id=current.user.id,
        week_start=metadata.week_start,
        device_uuid=metadata.device_uuid,
        device_timestamp=metadata.device_timestamp,
        server_receipt_at=datetime.now(UTC),
        capture_source="live_camera",
        storage_uri=storage_uri,
        checksum=checksum,
        image_mime_type=file.content_type or "application/octet-stream",
        image_size_bytes=size,
        image_width=width,
        image_height=height,
        geom=(
            f"SRID=4326;POINT({metadata.longitude} {metadata.latitude})"
            if metadata.latitude is not None and metadata.longitude is not None
            else None
        ),
    )
    db.add(item)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Weekly camera capture already exists") from exc
    db.refresh(item)
    responsible_ids = [
        str(row.officer_id)
        for row in db.scalars(
            select(__import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer).where(
                __import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer.work_id == work.id,
                __import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer.deleted_at.is_(None),
            )
        )
    ]
    publish_event({
        "type": "weekly_camera",
        "work_id": str(work.id),
        "mandal_id": str(work.mandal_id),
        "gram_panchayat_id": str(work.gram_panchayat_id) if work.gram_panchayat_id else None,
        "habitation_id": str(work.habitation_id) if work.habitation_id else None,
        "assigned_officer_id": str(work.assigned_officer_id) if work.assigned_officer_id else None,
        "responsible_officer_ids": responsible_ids,
        "user_id": str(current.user.id),
        "week_start": str(metadata.week_start),
    })
    return WeeklyCameraResponse.model_validate(item, from_attributes=True)


@router.get("/history", response_model=list[WeeklyCameraResponse])
def history(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("weekly_camera.read"))],
    work_id: UUID | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[WeeklyCameraResponse]:
    statement = select(WeeklyCameraCapture).where(
        WeeklyCameraCapture.deleted_at.is_(None)
    )
    if work_id:
        statement = statement.where(WeeklyCameraCapture.work_id == work_id)
    items = list(db.scalars(statement.order_by(WeeklyCameraCapture.week_start.desc())))
    result = []
    for item in items:
        work = db.get(Work, item.work_id)
        if work_in_scope(db, current.user, work):
            result.append(item)
    return [
        WeeklyCameraResponse.model_validate(item, from_attributes=True)
        for item in result[skip : skip + limit]
    ]
