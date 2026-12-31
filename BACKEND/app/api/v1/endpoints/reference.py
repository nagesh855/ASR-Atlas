from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import GramPanchayat, Habitation, Mandal, Road, Structure
from app.security.authorization import AuthenticatedUser, require_permission
from app.security.gis_scope import scope_filter

router = APIRouter()


def _rows(db: Session, model, user, limit: int = 1000, **scope) -> list[dict]:
    statement = select(model).where(model.deleted_at.is_(None))
    allowed, condition = scope_filter(
        db,
        user,
        mandal_column=scope["mandal_column"],
        gram_panchayat_column=scope.get("gram_panchayat_column"),
        habitation_column=scope.get("habitation_column"),
        mandal_subquery_column=scope.get("mandal_subquery_column"),
        mandal_lookup_column=scope.get("mandal_lookup_column"),
    )
    if not allowed:
        return []
    if condition is not None:
        statement = statement.where(condition)
    items = db.scalars(statement.limit(limit))
    return [
        {
            "id": str(item.id),
            "code": getattr(item, "code", None),
            "name": item.name,
            "mandal_id": str(getattr(item, "mandal_id", "")) or None,
            "gram_panchayat_id": str(getattr(item, "gram_panchayat_id", "")) or None,
            "habitation_id": str(getattr(item, "habitation_id", "")) or None,
            "doli_status": getattr(item, "doli_status", None),
            "no_linked_work": getattr(item, "no_linked_work", None),
            "no_road_work": getattr(item, "no_road_work", None),
            "suspected_no_road": getattr(item, "suspected_no_road", None),
        }
        for item in items
    ]


@router.get("/mandals")
def mandals(db: Annotated[Session, Depends(get_db)], current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))]) -> list[dict]:
    return _rows(db, Mandal, current.user, mandal_column=Mandal.id)


@router.get("/gram-panchayats")
def gram_panchayats(db: Annotated[Session, Depends(get_db)], current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))]) -> list[dict]:
    return _rows(db, GramPanchayat, current.user, mandal_column=GramPanchayat.mandal_id, gram_panchayat_column=GramPanchayat.id)


@router.get("/habitations")
def habitations(db: Annotated[Session, Depends(get_db)], current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))]) -> list[dict]:
    return _rows(db, Habitation, current.user, mandal_column=Habitation.gram_panchayat_id, gram_panchayat_column=Habitation.gram_panchayat_id, habitation_column=Habitation.id, mandal_subquery_column=GramPanchayat.id, mandal_lookup_column=GramPanchayat.mandal_id)


@router.get("/roads")
def roads(db: Annotated[Session, Depends(get_db)], current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))]) -> list[dict]:
    return _rows(db, Road, current.user, mandal_column=Road.mandal_id)


@router.get("/structures")
def structures(db: Annotated[Session, Depends(get_db)], current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))]) -> list[dict]:
    return _rows(db, Structure, current.user, mandal_column=Structure.mandal_id, gram_panchayat_column=Structure.gram_panchayat_id, habitation_column=Structure.habitation_id)


@router.get("/habitations/unconnected")
def unconnected_habitations(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))],
) -> list[dict]:
    statement = select(Habitation).where(
        Habitation.deleted_at.is_(None),
        (Habitation.suspected_no_road.is_(True))
        | (Habitation.no_road_work.is_(True)),
    )
    allowed, condition = scope_filter(
        db,
        current.user,
        mandal_column=Habitation.gram_panchayat_id,
        gram_panchayat_column=Habitation.gram_panchayat_id,
        habitation_column=Habitation.id,
        mandal_subquery_column=GramPanchayat.id,
        mandal_lookup_column=GramPanchayat.mandal_id,
    )
    if not allowed:
        return []
    if condition is not None:
        statement = statement.where(condition)
    items = db.scalars(statement)
    return [
        {
            "id": str(item.id),
            "code": item.code,
            "name": item.name,
            "suspected_no_road": item.suspected_no_road,
            "no_road_work": item.no_road_work,
            "no_linked_work": item.no_linked_work,
            "doli_status": item.doli_status,
        }
        for item in items
    ]


@router.get("/habitations/doli")
def doli_habitations(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("gis.read"))],
) -> list[dict]:
    statement = select(Habitation).where(
        Habitation.deleted_at.is_(None),
        Habitation.doli_status.is_not(None),
    )
    allowed, condition = scope_filter(
        db,
        current.user,
        mandal_column=Habitation.gram_panchayat_id,
        gram_panchayat_column=Habitation.gram_panchayat_id,
        habitation_column=Habitation.id,
        mandal_subquery_column=GramPanchayat.id,
        mandal_lookup_column=GramPanchayat.mandal_id,
    )
    if not allowed:
        return []
    if condition is not None:
        statement = statement.where(condition)
    items = db.scalars(statement)
    return [
        {
            "id": str(item.id),
            "code": item.code,
            "name": item.name,
            "doli_status": item.doli_status,
        }
        for item in items
    ]
