from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    GramPanchayat,
    Habitation,
    Mandal,
    User,
    UserJurisdictionAssignment,
)


def allowed_scope_ids(db: Session, user: User) -> dict[str, set[UUID]]:
    if user.role.code == "super_admin":
        return {"system": {UUID(int=0)}}
    result: dict[str, set[UUID]] = {
        "district": set(),
        "mandal": set(),
        "gram_panchayat": set(),
        "habitation": set(),
    }
    assignments = [
        item for item in user.jurisdiction_assignments if item.deleted_at is None
    ]
    for assignment in assignments:
        result[assignment.scope_type].add(
            {
                "district": assignment.jurisdiction_id,
                "mandal": assignment.mandal_id,
                "gram_panchayat": assignment.gram_panchayat_id,
                "habitation": assignment.habitation_id,
            }[assignment.scope_type]
        )
    if result["district"]:
        mandal_ids = db.scalars(
            select(Mandal.id).where(Mandal.jurisdiction_id.in_(result["district"]))
        )
        result["mandal"].update(mandal_ids)
    if result["mandal"]:
        gp_ids = db.scalars(
            select(GramPanchayat.id).where(
                GramPanchayat.mandal_id.in_(result["mandal"])
            )
        )
        result["gram_panchayat"].update(gp_ids)
    if result["gram_panchayat"]:
        habitation_ids = db.scalars(
            select(Habitation.id).where(
                Habitation.gram_panchayat_id.in_(result["gram_panchayat"])
            )
        )
        result["habitation"].update(habitation_ids)
    return result


def scope_filter(
    db: Session,
    user: User,
    *,
    mandal_column,
    gram_panchayat_column=None,
    habitation_column=None,
    mandal_subquery_column=None,
    mandal_lookup_column=None,
) -> tuple[bool, object | None]:
    scope = allowed_scope_ids(db, user)
    if user.role.code == "super_admin":
        return True, None
    if not any(scope.values()):
        return False, None
    conditions = []
    if scope["mandal"]:
        if mandal_subquery_column is not None and mandal_lookup_column is not None:
            from sqlalchemy import select
            subquery = select(mandal_subquery_column).where(
                mandal_lookup_column.in_(scope["mandal"])
            )
            conditions.append(mandal_column.in_(subquery))
        else:
            conditions.append(mandal_column.in_(scope["mandal"]))
    if gram_panchayat_column is not None and scope["gram_panchayat"]:
        conditions.append(gram_panchayat_column.in_(scope["gram_panchayat"]))
    if habitation_column is not None and scope["habitation"]:
        conditions.append(habitation_column.in_(scope["habitation"]))
    if not conditions:
        return False, None
    from sqlalchemy import or_
    return True, or_(*conditions)
