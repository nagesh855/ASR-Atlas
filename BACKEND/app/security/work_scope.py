from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Work, WorkResponsibleOfficer
from app.security.gis_scope import allowed_scope_ids


def work_in_scope(db: Session, current_user, work: Work) -> bool:
    if current_user.role.code == "super_admin":
        return True
    if current_user.role.code == "field_engineer":
        officer = current_user.officer
        if officer is None:
            return False
        if work.assigned_officer_id == officer.id:
            return True
        responsible = db.scalars(
            select(WorkResponsibleOfficer.id).where(
                WorkResponsibleOfficer.work_id == work.id,
                WorkResponsibleOfficer.officer_id == officer.id,
                WorkResponsibleOfficer.deleted_at.is_(None),
            )
        ).first()
        return responsible is not None
    scope = allowed_scope_ids(db, current_user)
    if scope["mandal"] and work.mandal_id in scope["mandal"]:
        return True
    if scope["gram_panchayat"] and work.gram_panchayat_id in scope["gram_panchayat"]:
        return True
    if scope["habitation"] and work.habitation_id in scope["habitation"]:
        return True
    return False
