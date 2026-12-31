from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.db.models import (
    Department,
    Inspection,
    Jurisdiction,
    Mandal,
    Notification,
    ReviewDecision,
    Role,
    User,
    UserJurisdictionAssignment,
    Work,
)
from app.schemas.reviews import AcceptRequest, ReturnRequest
from app.security.authorization import AuthenticatedUser
from app.services.reviews import ReviewService


def create_role(db, code: str) -> Role:
    role = Role(code=code, name=code.replace("_", " ").title())
    db.add(role)
    db.flush()
    return role


def create_user(db, role: Role, username: str) -> User:
    user = User(
        username=username,
        email=f"{username}@example.test",
        password_hash="unused",
        full_name=username.title(),
        role_id=role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def create_work(db, mandal: Mandal, department: Department) -> Work:
    work = Work(
        work_code=f"WORK-{uuid4().hex[:8]}",
        name="Review Work",
        mandal_id=mandal.id,
        department_id=department.id,
        work_type="road",
    )
    db.add(work)
    db.flush()
    return work


def create_inspection(db, work: Work, inspector: User) -> Inspection:
    now = datetime.now(UTC)
    inspection = Inspection(
        work_id=work.id,
        inspector_user_id=inspector.id,
        inspection_uuid=uuid4(),
        device_timestamp=now,
        server_receipt_at=now,
        inspection_date=now,
        payload_hash="a" * 64,
        source="direct",
        sync_status="synced",
        review_status="pending_review",
    )
    db.add(inspection)
    db.flush()
    return inspection


def test_accept_return_notifications_history_and_permissions(session_factory) -> None:
    db = session_factory()
    ae_role = create_role(db, "assistant_engineer")
    field_role = create_role(db, "field_engineer")
    ae = create_user(db, ae_role, "ae")
    field = create_user(db, field_role, "field")
    inspector = create_user(db, field_role, "inspector")
    district = Jurisdiction(code="d1", name="District", level="district")
    db.add(district)
    db.flush()
    mandal = Mandal(code="m1", name="Mandal", jurisdiction_id=district.id)
    department = Department(code="dept", name="Department")
    db.add_all([mandal, department])
    db.flush()
    db.add(
        UserJurisdictionAssignment(
            user_id=ae.id,
            scope_type="district",
            jurisdiction_id=district.id,
        )
    )
    work = create_work(db, mandal, department)
    accepted_inspection = create_inspection(db, work, inspector)
    returned_inspection = create_inspection(db, work, inspector)
    db.commit()
    ae_current = AuthenticatedUser(user=ae, role_code="assistant_engineer", permissions=set())
    field_current = AuthenticatedUser(
        user=field,
        role_code="field_engineer",
        permissions=set(),
    )
    service = ReviewService(db)
    with pytest.raises(HTTPException) as exc:
        service.accept(accepted_inspection.id, field_current, AcceptRequest(), None)
    assert exc.value.status_code == 403
    decision = service.accept(
        accepted_inspection.id,
        ae_current,
        AcceptRequest(reviewer_comments="Accepted"),
        None,
    )
    assert decision.decision == "accepted"
    assert accepted_inspection.review_status == "accepted"
    assert db.scalar(
        __import__("sqlalchemy").select(Notification.id).where(
            Notification.user_id == inspector.id,
            Notification.notification_type == "inspection_accepted",
        )
    )
    with pytest.raises(HTTPException) as exc:
        service.accept(accepted_inspection.id, ae_current, AcceptRequest(), None)
    assert exc.value.status_code == 409
    returned = service.return_inspection(
        returned_inspection.id,
        ae_current,
        ReturnRequest(
            return_reason="Recapture",
            correction_deadline=datetime.now(UTC) + timedelta(days=2),
            reviewer_comments="Same viewpoint",
        ),
        None,
    )
    assert returned.decision == "returned"
    assert returned_inspection.review_status == "returned"
    assert returned_inspection.correction_deadline is not None
    assert db.scalar(
        __import__("sqlalchemy").select(Notification.id).where(
            Notification.user_id == inspector.id,
            Notification.notification_type == "inspection_returned",
        )
    )
    history = db.scalars(
        __import__("sqlalchemy").select(ReviewDecision).where(
            ReviewDecision.inspection_id.in_(
                [accepted_inspection.id, returned_inspection.id]
            )
        )
    )
    assert len(list(history)) == 2
    db.close()
