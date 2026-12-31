from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import Inspection
from app.schemas.reviews import (
    AcceptRequest,
    AIComparisonSummary,
    ReviewDecisionResponse,
    ReviewDetailResponse,
    ReviewHistoryResponse,
    ReviewListResponse,
    ReturnRequest,
)
from app.security.authorization import AuthenticatedUser, require_permission
from app.security.work_scope import work_in_scope
from app.services.reviews import ReviewService

router = APIRouter()


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _decision_response(decision) -> ReviewDecisionResponse:
    return ReviewDecisionResponse.model_validate(decision, from_attributes=True)


def _detail_response(detail: dict) -> ReviewDetailResponse:
    inspection = detail["inspection"]
    previous = detail["previous"]
    comparison = detail["comparison"]
    decisions = detail["decisions"]
    ai = None
    if comparison:
        ai = AIComparisonSummary(
            id=comparison.id,
            result_category=comparison.result_category,
            explanation=comparison.explanation,
            provider=comparison.provider,
            model_version=comparison.model_version,
            comparison_at=comparison.comparison_at,
            viewpoint_match=comparison.viewpoint_match,
            previous_image_id=comparison.previous_image_id,
            current_image_id=comparison.current_image_id,
        )
    return ReviewDetailResponse(
        inspection_id=inspection.id,
        inspection_uuid=inspection.inspection_uuid,
        work_id=inspection.work_id,
        inspector_user_id=inspection.inspector_user_id,
        review_status=inspection.review_status,
        correction_deadline=inspection.correction_deadline,
        accepted_at=inspection.accepted_at,
        returned_at=inspection.returned_at,
        resubmission_of_inspection_id=inspection.resubmission_of_inspection_id,
        resubmission_count=inspection.resubmission_count,
        device_timestamp=inspection.device_timestamp,
        server_receipt_at=inspection.server_receipt_at,
        remarks=inspection.remarks,
        visible_progress=inspection.visible_progress,
        no_visible_progress_reason=inspection.no_visible_progress_reason,
        previous_inspection_id=previous.id if previous else None,
        previous_inspection_uuid=previous.inspection_uuid if previous else None,
        previous_device_timestamp=previous.device_timestamp if previous else None,
        ai_comparison=ai,
        decisions=[_decision_response(item) for item in decisions],
    )


@router.get("", response_model=ReviewListResponse)
def list_reviews(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("reviews.read"))],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> ReviewListResponse:
    statement = select(Inspection).where(
        Inspection.deleted_at.is_(None),
        Inspection.review_status == "pending_review",
    )
    items = list(db.scalars(statement.order_by(Inspection.server_receipt_at.asc())))
    service = ReviewService(db)
    details = []
    for item in items:
        if work_in_scope(db, current.user, item.work):
            details.append(service.detail(item.id, current.user))
    total = len(details)
    page = details[skip : skip + limit]
    return ReviewListResponse(
        items=[_detail_response(item) for item in page],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post("/{inspection_id}/accept", response_model=ReviewDecisionResponse)
def accept_review(
    inspection_id: UUID,
    data: AcceptRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("reviews.decide"))],
) -> ReviewDecisionResponse:
    decision = ReviewService(db).accept(
        inspection_id,
        current,
        data,
        client_ip(request),
    )
    return _decision_response(decision)


@router.post("/{inspection_id}/return", response_model=ReviewDecisionResponse)
def return_review(
    inspection_id: UUID,
    data: ReturnRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("reviews.decide"))],
) -> ReviewDecisionResponse:
    decision = ReviewService(db).return_inspection(
        inspection_id,
        current,
        data,
        client_ip(request),
    )
    return _decision_response(decision)


@router.get("/history", response_model=ReviewHistoryResponse)
def review_history(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("reviews.read"))],
    inspection_id: UUID | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> ReviewHistoryResponse:
    decisions, total = ReviewService(db).history(
        current.user,
        inspection_id=inspection_id,
        skip=skip,
        limit=limit,
    )
    return ReviewHistoryResponse(
        items=[_decision_response(item) for item in decisions],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{inspection_id}", response_model=ReviewDetailResponse)
def get_review(
    inspection_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("reviews.read"))],
) -> ReviewDetailResponse:
    return _detail_response(ReviewService(db).detail(inspection_id, current.user))
