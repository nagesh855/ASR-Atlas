from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import AIComparison, ReviewDecision
from app.schemas.ai import (
    AIComparisonResponse,
    AIHistoryResponse,
    CompareRequest,
    ImageValidationResponse,
)
from app.security.authorization import AuthenticatedUser, require_permission
from app.security.image_analysis import image_quality, perceptual_hash
from app.security.inspection_validation import decode_and_validate_image
from app.services.ai_comparison import AIComparisonService
from app.services.storage import (
    StorageError,
    get_storage,
    validate_local_signed_url,
)
from app.security.work_scope import work_in_scope

router = APIRouter()


def _response(db: Session, item: AIComparison) -> AIComparisonResponse:
    storage = get_storage()
    previous_url = None
    current_url = None
    if item.previous_image:
        previous_url = storage.signed_url(
            item.previous_image.storage_uri,
            300,
        )
    if item.current_image:
        current_url = storage.signed_url(item.current_image.storage_uri, 300)
    review = db.scalars(
        select(ReviewDecision)
        .where(ReviewDecision.comparison_id == item.id)
        .order_by(ReviewDecision.created_at.desc())
    ).first()
    return AIComparisonResponse(
        id=item.id,
        inspection_id=item.inspection_id,
        previous_image_id=item.previous_image_id,
        current_image_id=item.current_image_id,
        result_category=item.result_category,
        explanation=item.explanation,
        provider=item.provider,
        model_version=item.model_version,
        comparison_at=item.comparison_at,
        quality_information=item.quality_information,
        previous_sha256=item.previous_sha256,
        current_sha256=item.current_sha256,
        viewpoint_match=item.viewpoint_match,
        viewpoint_distance_meters=(
            float(item.viewpoint_distance_meters)
            if item.viewpoint_distance_meters is not None
            else None
        ),
        perceptual_hash_distance=item.perceptual_hash_distance,
        inspection_gap_days=item.inspection_gap_days,
        previous_signed_url=previous_url,
        current_signed_url=current_url,
        review_decision=review.decision if review else None,
    )


@router.post("/compare", response_model=AIComparisonResponse)
def compare(
    request: CompareRequest,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("ai.compare"))],
) -> AIComparisonResponse:
    try:
        item = AIComparisonService(db).compare(
            request.inspection_id,
            current.user,
            request.force,
        )
    except StorageError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return _response(db, item)


@router.get("/results", response_model=AIComparisonResponse)
def results(
    inspection_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("ai.read"))],
) -> AIComparisonResponse:
    item = db.scalars(
        select(AIComparison)
        .where(AIComparison.inspection_id == inspection_id)
        .order_by(AIComparison.comparison_at.desc())
    ).first()
    if item is None:
        raise HTTPException(status_code=404, detail="AI comparison not found")
    if not work_in_scope(db, current.user, item.inspection.work):
        raise HTTPException(status_code=403, detail="Comparison outside jurisdiction")
    return _response(db, item)


@router.get("/history", response_model=AIHistoryResponse)
def history(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("ai.read"))],
    work_id: UUID | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> AIHistoryResponse:
    statement = select(AIComparison)
    if work_id:
        from app.db.models import Inspection
        statement = statement.join(
            Inspection,
            Inspection.id == AIComparison.inspection_id,
        ).where(Inspection.work_id == work_id)
    items = list(db.scalars(statement.order_by(AIComparison.comparison_at.desc())))
    items = [
        item
        for item in items
        if work_in_scope(db, current.user, item.inspection.work)
    ]
    total = len(items)
    page = items[skip : skip + limit]
    return AIHistoryResponse(
        items=[_response(db, item) for item in page],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post("/image-validation", response_model=ImageValidationResponse)
async def image_validation(
    file: Annotated[UploadFile, File(...)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("ai.read"))],
) -> ImageValidationResponse:
    content = await file.read()
    try:
        checksum, size, width, height, image_format = decode_and_validate_image(
            content,
            mime_type=file.content_type or "application/octet-stream",
            filename=file.filename or "image.jpg",
            expected_checksum=None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    quality = image_quality(content)
    quality["perceptual_hash"] = perceptual_hash(content)
    return ImageValidationResponse.model_validate(quality)


@router.get("/image/{key}")
def local_signed_image(
    key: str,
    expires: int,
    signature: str,
) -> Response:
    if not validate_local_signed_url(key, expires, signature):
        raise HTTPException(status_code=403, detail="Invalid or expired signed URL")
    try:
        content = get_storage().get(f"local://{key}")
    except StorageError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(content=content, media_type="application/octet-stream")
