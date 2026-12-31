from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.gis import ImportResponse
from app.security.authorization import AuthenticatedUser, require_permission
from app.services.gis_import import import_file

router = APIRouter()


@router.post("", response_model=ImportResponse)
async def data_import(
    target_entity: str,
    file: Annotated[UploadFile, File(...)],
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("gis.import"))],
) -> ImportResponse:
    content = await file.read()
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File exceeds 50 MB")
    try:
        record = import_file(
            db,
            content=content,
            filename=file.filename or "upload",
            target_entity=target_entity,
            actor_user_id=current.user.id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ImportResponse(
        import_id=record.id,
        status=record.status,
        source_format=record.source_format,
        target_entity=record.target_entity,
        rows_total=record.rows_total,
        rows_imported=record.rows_imported,
        rows_rejected=record.rows_rejected,
        errors=record.errors or [],
        summary=record.summary or {},
    )
