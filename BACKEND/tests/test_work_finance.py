from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.db.models import (
    Department,
    Jurisdiction,
    Mandal,
    Role,
    User,
    UserJurisdictionAssignment,
)
from app.schemas.finance import BillCreate, BillUpdate, PaymentCreate
from app.schemas.works import WorkCreate, WorkProgressCreate, WorkUpdate
from app.security.authorization import AuthenticatedUser
from app.services.finance import FinanceService
from app.services.works import WorkService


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


def create_mandal(db, code: str, jurisdiction: Jurisdiction) -> Mandal:
    mandal = Mandal(code=code, name=code.title(), jurisdiction_id=jurisdiction.id)
    db.add(mandal)
    db.flush()
    return mandal


def test_work_creation_update_handover_and_progress(session_factory) -> None:
    db = session_factory()
    role = create_role(db, "super_admin")
    user = create_user(db, role, "admin")
    district = Jurisdiction(code="d1", name="District", level="district")
    db.add(district)
    db.flush()
    mandal = create_mandal(db, "m1", district)
    department = Department(code="dept", name="Department")
    db.add(department)
    db.commit()
    current = AuthenticatedUser(user=user, role_code="super_admin", permissions=set())
    work_data = WorkCreate(
        work_code="WORK-1",
        name="Test Work",
        mandal_id=mandal.id,
        department_id=department.id,
        work_type="road",
        sanction_amount=Decimal("1000"),
    )
    work = WorkService(db).create(work_data, current.user)
    assert work.work_code == "WORK-1"
    updated = WorkService(db).update(
        work.id,
        current,
        WorkUpdate(status="in_progress", handover_status="not_handed_over"),
    )
    assert updated.status == "in_progress"
    WorkService(db).progress(
        work.id,
        current,
        WorkProgressCreate(
            progress_date=date.today(),
            physical_progress_percent=Decimal("100"),
            is_100_percent_complete=True,
        ),
    )
    assert WorkService(db).get(work.id, current).handover_status == "not_handed_over"
    handed = WorkService(db).update(
        work.id,
        current,
        WorkUpdate(handover_status="handed_over"),
    )
    assert handed.handover_status == "handed_over"
    db.close()


def test_financial_pending_calculation_and_duplicate_payment(session_factory) -> None:
    db = session_factory()
    role = create_role(db, "super_admin")
    user = create_user(db, role, "finance_admin")
    district = Jurisdiction(code="d2", name="District 2", level="district")
    db.add(district)
    db.flush()
    mandal = create_mandal(db, "m2", district)
    department = Department(code="dept2", name="Department 2")
    db.add(department)
    db.commit()
    current = AuthenticatedUser(user=user, role_code="super_admin", permissions=set())
    work = WorkService(db).create(
        WorkCreate(
            work_code="WORK-2",
            name="Finance Work",
            mandal_id=mandal.id,
            department_id=department.id,
            work_type="building",
            sanction_amount=Decimal("1000"),
        ),
        current.user,
    )
    bill = FinanceService(db).create_bill(
        BillCreate(
            work_id=work.id,
            bill_number="BILL-1",
            bill_date=date.today(),
            bill_amount=Decimal("500"),
            net_passed_amount=Decimal("100"),
            certified_bill_status="uncertified",
        ),
        current.user,
    )
    bill = FinanceService(db).update_bill(
        bill.id,
        BillUpdate(
            certified_bill_status="certified",
            net_passed_amount=Decimal("100"),
        ),
        current.user,
    )
    FinanceService(db).create_payment(
        PaymentCreate(
            bill_id=bill.id,
            payment_reference="PAY-1",
            certified_amount=Decimal("40"),
            certified_date=date.today(),
        ),
        current.user,
    )
    summary = FinanceService(db).summary(work.id, current.user)
    assert summary["pending_certified_payment"] == Decimal("60")
    assert summary["expenditure"] == Decimal("40")
    with pytest.raises(HTTPException) as exc:
        FinanceService(db).create_payment(
            PaymentCreate(
                bill_id=bill.id,
                payment_reference="PAY-1",
                certified_amount=Decimal("20"),
                certified_date=date.today(),
            ),
            current.user,
        )
    assert exc.value.status_code == 409
    with pytest.raises(HTTPException) as exc:
        FinanceService(db).create_payment(
            PaymentCreate(
                bill_id=bill.id,
                payment_reference="PAY-2",
                certified_amount=Decimal("61"),
                certified_date=date.today(),
            ),
            current.user,
        )
    assert exc.value.status_code == 422
    db.close()


def test_jurisdiction_restriction(session_factory) -> None:
    db = session_factory()
    role = create_role(db, "district_officer")
    user = create_user(db, role, "district_user")
    district1 = Jurisdiction(code="d3", name="District 3", level="district")
    district2 = Jurisdiction(code="d4", name="District 4", level="district")
    db.add_all([district1, district2])
    db.flush()
    mandal1 = create_mandal(db, "m3", district1)
    mandal2 = create_mandal(db, "m4", district2)
    department = Department(code="dept3", name="Department 3")
    db.add(department)
    db.flush()
    db.add(
        UserJurisdictionAssignment(
            user_id=user.id,
            scope_type="district",
            jurisdiction_id=district1.id,
        )
    )
    db.commit()
    current = AuthenticatedUser(user=user, role_code="district_officer", permissions=set())
    work1 = WorkService(db).create(
        WorkCreate(
            work_code="WORK-3",
            name="Allowed",
            mandal_id=mandal1.id,
            department_id=department.id,
            work_type="road",
        ),
        current.user,
    )
    assert WorkService(db).get(work1.id, current).id == work1.id
    with pytest.raises(HTTPException) as exc:
        WorkService(db).create(
            WorkCreate(
                work_code="WORK-4",
                name="Outside",
                mandal_id=mandal2.id,
                department_id=department.id,
                work_type="road",
            ),
            current.user,
        )
    assert exc.value.status_code == 403
    db.close()
