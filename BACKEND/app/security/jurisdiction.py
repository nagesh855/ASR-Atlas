from uuid import UUID

from sqlalchemy.orm import Session

from app.db.models import (
    GramPanchayat,
    Habitation,
    Mandal,
    User,
    UserJurisdictionAssignment,
)


def _target_assignment_scope(
    db: Session, assignment: UserJurisdictionAssignment
) -> tuple[str, UUID | None]:
    if assignment.scope_type == "district":
        return "district", assignment.jurisdiction_id
    if assignment.scope_type == "mandal":
        return "mandal", assignment.mandal_id
    if assignment.scope_type == "gram_panchayat":
        return "gram_panchayat", assignment.gram_panchayat_id
    return "habitation", assignment.habitation_id


def _assignment_contains(
    db: Session,
    current: UserJurisdictionAssignment,
    target: UserJurisdictionAssignment,
) -> bool:
    target_scope, target_id = _target_assignment_scope(db, target)
    if current.scope_type == "district":
        if target_scope == "district":
            return current.jurisdiction_id == target_id
        if target_scope == "mandal":
            mandal = db.get(Mandal, target_id)
            return bool(mandal and mandal.jurisdiction_id == current.jurisdiction_id)
        if target_scope == "gram_panchayat":
            gp = db.get(GramPanchayat, target_id)
            mandal = db.get(Mandal, gp.mandal_id) if gp else None
            return bool(mandal and mandal.jurisdiction_id == current.jurisdiction_id)
        habitation = db.get(Habitation, target_id)
        gp = db.get(GramPanchayat, habitation.gram_panchayat_id) if habitation else None
        mandal = db.get(Mandal, gp.mandal_id) if gp else None
        return bool(mandal and mandal.jurisdiction_id == current.jurisdiction_id)
    if current.scope_type == "mandal":
        if target_scope == "mandal":
            return current.mandal_id == target_id
        if target_scope == "gram_panchayat":
            gp = db.get(GramPanchayat, target_id)
            return bool(gp and gp.mandal_id == current.mandal_id)
        habitation = db.get(Habitation, target_id)
        gp = db.get(GramPanchayat, habitation.gram_panchayat_id) if habitation else None
        return bool(gp and gp.mandal_id == current.mandal_id)
    if current.scope_type == "gram_panchayat":
        if target_scope == "gram_panchayat":
            return current.gram_panchayat_id == target_id
        habitation = db.get(Habitation, target_id)
        return bool(habitation and habitation.gram_panchayat_id == current.gram_panchayat_id)
    return current.habitation_id == target_id


def user_has_jurisdiction_access(
    db: Session, current_user: User, target_user: User
) -> bool:
    if current_user.role.code == "super_admin":
        return True
    current_assignments = [
        assignment
        for assignment in current_user.jurisdiction_assignments
        if assignment.deleted_at is None
    ]
    target_assignments = [
        assignment
        for assignment in target_user.jurisdiction_assignments
        if assignment.deleted_at is None
    ]
    return any(
        _assignment_contains(db, current_assignment, target_assignment)
        for current_assignment in current_assignments
        for target_assignment in target_assignments
    )
