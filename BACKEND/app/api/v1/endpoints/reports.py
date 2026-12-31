from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import Inspection, Work
from app.security.authorization import AuthenticatedUser, require_permission
from app.security.work_scope import work_in_scope
from app.workers.celery_app import celery_app

router = APIRouter()


def _task():
    if celery_app is None:
        raise HTTPException(status_code=503, detail="Celery worker unavailable")
    from app.workers.tasks import report_generate
    return report_generate


def _start(report_type: str, entity_id: UUID, current_user) -> dict:
    task = _task()
    result = task.delay(report_type, str(entity_id), "./reports")
    return {"task_id": result.id, "status": "queued", "report_type": report_type}


@router.post("/work/{work_id}")
def work_report(
    work_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("reports.generate"))],
) -> dict:
    work = db.get(Work, work_id)
    if work is None or not work_in_scope(db, current.user, work):
        raise HTTPException(status_code=403, detail="Work unavailable or outside jurisdiction")
    return _start("work", work_id, current.user)


@router.post("/financial/{work_id}")
def financial_report(
    work_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("reports.generate"))],
) -> dict:
    work = db.get(Work, work_id)
    if work is None or not work_in_scope(db, current.user, work):
        raise HTTPException(status_code=403, detail="Work unavailable or outside jurisdiction")
    return _start("financial", work_id, current.user)


@router.post("/inspection/{inspection_id}")
def inspection_report(
    inspection_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("reports.generate"))],
) -> dict:
    inspection = db.get(Inspection, inspection_id)
    if inspection is None or not work_in_scope(db, current.user, inspection.work):
        raise HTTPException(status_code=403, detail="Inspection unavailable or outside jurisdiction")
    return _start("inspection", inspection_id, current.user)


@router.get("/status/{task_id}")
def report_status(
    task_id: str,
    current: Annotated[AuthenticatedUser, Depends(require_permission("reports.read"))],
) -> dict:
    if celery_app is None:
        raise HTTPException(status_code=503, detail="Celery worker unavailable")
    result = celery_app.AsyncResult(task_id)
    return {"task_id": task_id, "status": result.status, "result": result.result}
