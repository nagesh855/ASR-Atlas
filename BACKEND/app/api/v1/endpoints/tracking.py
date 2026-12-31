from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import DeviceRegistration, FieldLocationUpdate, Work
from app.schemas.sidebar import TrackingCreate, TrackingResponse
from app.security.authorization import AuthenticatedUser, require_permission
from app.security.work_scope import work_in_scope
from app.services.event_bus import publish_event

router = APIRouter()


@router.post("/live", response_model=TrackingResponse)
def live_location(
    data: TrackingCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("tracking.submit"))],
) -> TrackingResponse:
    work = db.get(Work, data.work_id)
    if work is None or work.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Work not found")
    if not work_in_scope(db, current.user, work):
        raise HTTPException(status_code=403, detail="Work outside jurisdiction")
    device = db.scalars(
        select(DeviceRegistration).where(
            DeviceRegistration.device_uuid == data.device_uuid,
            DeviceRegistration.deleted_at.is_(None),
        )
    ).first()
    if device is None or device.user_id != current.user.id:
        raise HTTPException(status_code=403, detail="Device is not registered to this user")
    item = FieldLocationUpdate(
        user_id=current.user.id,
        work_id=work.id,
        device_uuid=data.device_uuid,
        device_timestamp=data.device_timestamp,
        server_receipt_at=datetime.now(UTC),
        gps_accuracy_meters=data.gps_accuracy_meters,
        geom=f"SRID=4326;POINT({data.longitude} {data.latitude})",
        source=data.source,
    )
    db.add(item)
    db.commit()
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
        "type": "field_location",
        "work_id": str(work.id),
        "mandal_id": str(work.mandal_id),
        "gram_panchayat_id": str(work.gram_panchayat_id) if work.gram_panchayat_id else None,
        "habitation_id": str(work.habitation_id) if work.habitation_id else None,
        "assigned_officer_id": str(work.assigned_officer_id) if work.assigned_officer_id else None,
        "responsible_officer_ids": responsible_ids,
        "user_id": str(current.user.id),
        "device_timestamp": data.device_timestamp.isoformat(),
        "latitude": data.latitude,
        "longitude": data.longitude,
        "gps_accuracy_meters": data.gps_accuracy_meters,
    })
    return TrackingResponse.model_validate(item, from_attributes=True)


@router.get("/history", response_model=list[TrackingResponse])
def tracking_history(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("tracking.read"))],
    work_id: UUID | None = None,
    user_id: UUID | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[TrackingResponse]:
    statement = select(FieldLocationUpdate)
    if work_id:
        statement = statement.where(FieldLocationUpdate.work_id == work_id)
    if user_id:
        statement = statement.where(FieldLocationUpdate.user_id == user_id)
    if current.role_code == "field_engineer":
        statement = statement.where(FieldLocationUpdate.user_id == current.user.id)
    items = list(db.scalars(statement.order_by(FieldLocationUpdate.device_timestamp.desc())))
    result = []
    for item in items:
        work = db.get(Work, item.work_id)
        if work_in_scope(db, current.user, work):
            result.append(item)
    return [
        TrackingResponse.model_validate(item, from_attributes=True)
        for item in result[skip : skip + limit]
    ]
