from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import WorkAction, WorkBottleneck, WorkExtension, WorkProgress
from app.schemas.works import (
    WorkActionCreate,
    WorkActionResponse,
    WorkBottleneckCreate,
    WorkBottleneckResponse,
    WorkCreate,
    WorkExtensionCreate,
    WorkExtensionResponse,
    WorkListResponse,
    WorkProgressCreate,
    WorkProgressResponse,
    WorkResponse,
    WorkUpdate,
)
from app.security.authorization import AuthenticatedUser, require_permission
from app.services.works import WorkService

router = APIRouter()


@router.post("", response_model=WorkResponse)
def create_work(
    data: WorkCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.create"))],
) -> WorkResponse:
    return WorkResponse.model_validate(
        WorkService(db).create(data, current.user),
        from_attributes=True,
    )


@router.get("", response_model=WorkListResponse)
def list_works(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.read"))],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    mandal_id: UUID | None = None,
    gram_panchayat_id: UUID | None = None,
    habitation_id: UUID | None = None,
    department_id: UUID | None = None,
    grant_id: UUID | None = None,
    work_type: str | None = None,
    status: str | None = None,
    year: int | None = Query(default=None, ge=1900, le=2100),
) -> WorkListResponse:
    items, total = WorkService(db).list_works(
        current.user,
        skip=skip,
        limit=limit,
        mandal_id=mandal_id,
        gram_panchayat_id=gram_panchayat_id,
        habitation_id=habitation_id,
        department_id=department_id,
        grant_id=grant_id,
        work_type=work_type,
        status=status,
        year=year,
    )
    return WorkListResponse(
        items=[WorkResponse.model_validate(item, from_attributes=True) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{work_id}", response_model=WorkResponse)
def get_work(
    work_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.read"))],
) -> WorkResponse:
    return WorkResponse.model_validate(
        WorkService(db).get(work_id, current.user), from_attributes=True
    )


@router.put("/{work_id}", response_model=WorkResponse)
def update_work(
    work_id: UUID,
    data: WorkUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.update"))],
) -> WorkResponse:
    return WorkResponse.model_validate(
        WorkService(db).update(work_id, current.user, data), from_attributes=True
    )


@router.delete("/{work_id}", status_code=204)
def delete_work(
    work_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.update"))],
) -> None:
    WorkService(db).delete(work_id, current.user)


@router.post("/{work_id}/progress", response_model=WorkProgressResponse)
def add_progress(
    work_id: UUID,
    data: WorkProgressCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.update"))],
) -> WorkProgressResponse:
    return WorkProgressResponse.model_validate(
        WorkService(db).progress(work_id, current.user, data), from_attributes=True
    )


@router.get("/{work_id}/progress", response_model=list[WorkProgressResponse])
def list_progress(
    work_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.read"))],
) -> list[WorkProgressResponse]:
    WorkService(db).get(work_id, current.user)
    items = db.scalars(
        select(WorkProgress).where(
            WorkProgress.work_id == work_id,
            WorkProgress.deleted_at.is_(None),
        ).order_by(WorkProgress.progress_date.desc())
    )
    return [WorkProgressResponse.model_validate(item, from_attributes=True) for item in items]


@router.post("/{work_id}/extensions", response_model=WorkExtensionResponse)
def add_extension(
    work_id: UUID,
    data: WorkExtensionCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.update"))],
) -> WorkExtensionResponse:
    return WorkExtensionResponse.model_validate(
        WorkService(db).extension(work_id, current.user, data), from_attributes=True
    )


@router.get("/{work_id}/extensions", response_model=list[WorkExtensionResponse])
def list_extensions(
    work_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.read"))],
) -> list[WorkExtensionResponse]:
    WorkService(db).get(work_id, current.user)
    items = db.scalars(
        select(WorkExtension).where(
            WorkExtension.work_id == work_id,
            WorkExtension.deleted_at.is_(None),
        )
    )
    return [WorkExtensionResponse.model_validate(item, from_attributes=True) for item in items]


@router.post("/{work_id}/bottlenecks", response_model=WorkBottleneckResponse)
def add_bottleneck(
    work_id: UUID,
    data: WorkBottleneckCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.update"))],
) -> WorkBottleneckResponse:
    return WorkBottleneckResponse.model_validate(
        WorkService(db).bottleneck(work_id, current.user, data), from_attributes=True
    )


@router.get("/{work_id}/bottlenecks", response_model=list[WorkBottleneckResponse])
def list_bottlenecks(
    work_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.read"))],
) -> list[WorkBottleneckResponse]:
    WorkService(db).get(work_id, current.user)
    items = db.scalars(
        select(WorkBottleneck).where(
            WorkBottleneck.work_id == work_id,
            WorkBottleneck.deleted_at.is_(None),
        )
    )
    return [WorkBottleneckResponse.model_validate(item, from_attributes=True) for item in items]


@router.post("/{work_id}/actions", response_model=WorkActionResponse)
def add_action(
    work_id: UUID,
    data: WorkActionCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.update"))],
) -> WorkActionResponse:
    return WorkActionResponse.model_validate(
        WorkService(db).action(work_id, current.user, data), from_attributes=True
    )


@router.get("/{work_id}/actions", response_model=list[WorkActionResponse])
def list_actions(
    work_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("works.read"))],
) -> list[WorkActionResponse]:
    WorkService(db).get(work_id, current.user)
    items = db.scalars(
        select(WorkAction).where(
            WorkAction.work_id == work_id,
            WorkAction.deleted_at.is_(None),
        ).order_by(WorkAction.deadline)
    )
    return [WorkActionResponse.model_validate(item, from_attributes=True) for item in items]
