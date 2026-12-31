from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import Inspection, SyncRecord
from app.schemas.inspections import (
    DeviceRegisterRequest,
    DeviceRegisterResponse,
    InspectionListResponse,
    InspectionResponse,
    InspectionSubmit,
    InspectionSyncRequest,
    InspectionSyncResponse,
    SyncStatusResponse,
)
from app.security.authorization import AuthenticatedUser, require_permission
from app.security.inspection_validation import parse_submit_metadata
from app.security.work_scope import work_in_scope
from app.services.inspections import InspectionService

router = APIRouter()


def _response(db: Session, inspection: Inspection) -> InspectionResponse:
    db.refresh(inspection, ["images"])
    return InspectionResponse.model_validate(inspection, from_attributes=True)


@router.post("", response_model=InspectionResponse)
async def submit_inspection(
    metadata_json: Annotated[str, Form(...)],
    file: Annotated[UploadFile, File(...)],
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("inspections.submit"))],
) -> InspectionResponse:
    try:
        metadata = parse_submit_metadata(metadata_json)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    content = await file.read()
    try:
        inspection = InspectionService(db).submit_direct(
            current_user=current,
            data=metadata,
            content=content,
            filename=file.filename or "inspection.jpg",
            mime_type=file.content_type or "application/octet-stream",
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _response(db, inspection)


@router.post("/sync", response_model=InspectionSyncResponse)
def sync_inspection(
    data: InspectionSyncRequest,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("inspections.submit"))],
) -> InspectionSyncResponse:
    result = InspectionService(db).sync(current, data)
    return InspectionSyncResponse.model_validate(result)


@router.get("", response_model=InspectionListResponse)
def list_inspections(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("inspections.read"))],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    work_id: UUID | None = None,
    user_id: UUID | None = None,
) -> InspectionListResponse:
    statement = select(Inspection).where(Inspection.deleted_at.is_(None))
    if work_id:
        statement = statement.where(Inspection.work_id == work_id)
    if user_id:
        statement = statement.where(Inspection.inspector_user_id == user_id)
    if current.role_code == "field_engineer":
        statement = statement.where(Inspection.inspector_user_id == current.user.id)
    items = list(db.scalars(statement.order_by(Inspection.device_timestamp.desc())))
    items = [
        item
        for item in items
        if work_in_scope(db, current.user, db.get(__import__("app.db.models", fromlist=["Work"]).Work, item.work_id))
    ]
    total = len(items)
    page = items[skip : skip + limit]
    return InspectionListResponse(
        items=[_response(db, item) for item in page],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/history", response_model=InspectionListResponse)
def inspection_history(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("inspections.read"))],
    work_id: UUID | None = None,
    user_id: UUID | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> InspectionListResponse:
    return list_inspections(db, current, skip, limit, work_id, user_id)


@router.get("/{inspection_id}", response_model=InspectionResponse)
def get_inspection(
    inspection_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("inspections.read"))],
) -> InspectionResponse:
    inspection = db.get(Inspection, inspection_id)
    if inspection is None or inspection.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Inspection not found")
    if current.role_code == "field_engineer" and inspection.inspector_user_id != current.user.id:
        raise HTTPException(status_code=403, detail="Inspection outside assigned user")
    work = db.get(__import__("app.db.models", fromlist=["Work"]).Work, inspection.work_id)
    if not work_in_scope(db, current.user, work):
        raise HTTPException(status_code=403, detail="Inspection outside jurisdiction")
    return _response(db, inspection)
