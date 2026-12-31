from base64 import b64encode
from datetime import UTC, datetime
from io import BytesIO
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.api.deps import get_db
from app.db.models import (
    Department,
    DeviceRegistration,
    Jurisdiction,
    Mandal,
    Officer,
    Permission,
    Role,
    RolePermission,
    User,
    Work,
)
from app.main import app
from app.security.inspection_validation import (
    decode_and_validate_image,
    validate_gps,
)
from app.security.passwords import hash_password
from app.security.tokens import create_access_token


def valid_png() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (2, 2), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def test_gps_and_image_validation() -> None:
    validate_gps(18.0, 82.0, 5)
    with pytest.raises(ValueError):
        validate_gps(91.0, 82.0, 5)
    content = valid_png()
    checksum, size, width, height, image_format = decode_and_validate_image(
        content,
        mime_type="image/png",
        filename="inspection.png",
        expected_checksum=None,
    )
    assert checksum
    assert size > 0
    assert width == height == 2
    assert image_format == "png"
    with pytest.raises(ValueError):
        decode_and_validate_image(
            b"invalid",
            mime_type="image/png",
            filename="inspection.png",
            expected_checksum=None,
        )


def create_role(db, code: str, permissions: list[str]) -> Role:
    role = Role(code=code, name=code.replace("_", " ").title())
    db.add(role)
    db.flush()
    for code_value in permissions:
        permission = db.scalars(
            __import__("sqlalchemy").select(Permission).where(Permission.code == code_value)
        ).first()
        if permission is None:
            permission = Permission(code=code_value, name=code_value)
            db.add(permission)
            db.flush()
        db.add(RolePermission(role_id=role.id, permission_id=permission.id))
    return role


def create_user(db, role: Role, username: str) -> User:
    user = User(
        username=username,
        email=f"{username}@example.test",
        password_hash=hash_password("A-secure-password-123"),
        full_name=username.title(),
        role_id=role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def create_work(db, mandal: Mandal, department: Department, officer: Officer) -> Work:
    work = Work(
        work_code=f"WORK-{uuid4().hex[:8]}",
        name="Inspection Work",
        mandal_id=mandal.id,
        department_id=department.id,
        assigned_officer_id=officer.id,
        work_type="road",
    )
    db.add(work)
    db.flush()
    return work


@pytest.fixture
def client(session_factory):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_sync_duplicate_conflict_retry_and_jurisdiction(client, session_factory) -> None:
    db = session_factory()
    field_role = create_role(
        db,
        "field_engineer",
        ["inspections.submit", "inspections.read", "devices.register", "sync.read"],
    )
    field = create_user(db, field_role, "field")
    other = create_user(db, field_role, "other")
    district = Jurisdiction(code="d1", name="District", level="district")
    db.add(district)
    db.flush()
    mandal = Mandal(code="m1", name="Mandal", jurisdiction_id=district.id)
    department = Department(code="dept", name="Department")
    db.add_all([mandal, department])
    db.flush()
    officer = Officer(
        user_id=field.id,
        employee_code="OFF-1",
        designation="Field Engineer",
        department_id=department.id,
    )
    other_officer = Officer(
        user_id=other.id,
        employee_code="OFF-2",
        designation="Field Engineer",
        department_id=department.id,
    )
    db.add_all([officer, other_officer])
    db.flush()
    work = create_work(db, mandal, department, officer)
    outside = create_work(db, mandal, department, other_officer)
    device_uuid = uuid4()
    db.add(
        DeviceRegistration(
            user_id=field.id,
            device_uuid=device_uuid,
            platform="android",
            device_info={"platform": "android"},
            registered_at=datetime.now(UTC),
        )
    )
    db.commit()
    access, _ = create_access_token(field.id, "field_engineer")
    headers = {"Authorization": f"Bearer {access}"}
    image_base64 = b64encode(valid_png()).decode()
    inspection_uuid = uuid4()
    payload = {
        "inspection_uuid": str(inspection_uuid),
        "work_id": str(work.id),
        "user_id": str(field.id),
        "device_uuid": str(device_uuid),
        "device_info": {"platform": "android"},
        "device_timestamp": datetime.now(UTC).isoformat(),
        "latitude": 18.0,
        "longitude": 82.0,
        "gps_accuracy_meters": 5,
        "remarks": "First",
        "visible_progress": True,
        "no_visible_progress_reason": None,
        "image_base64": image_base64,
        "image_mime_type": "image/png",
        "image_filename": "inspection.png",
        "image_checksum": None,
    }
    first = client.post("/api/v1/inspections/sync", json=payload, headers=headers)
    assert first.status_code == 200
    assert first.json()["status"] == "synced"
    duplicate = client.post("/api/v1/inspections/sync", json=payload, headers=headers)
    assert duplicate.json()["status"] == "duplicate"
    conflict_payload = dict(payload)
    conflict_payload["remarks"] = "Different"
    conflict = client.post(
        "/api/v1/inspections/sync", json=conflict_payload, headers=headers
    )
    assert conflict.json()["status"] == "conflict"
    invalid_payload = dict(payload)
    invalid_payload["inspection_uuid"] = str(uuid4())
    invalid_payload["image_base64"] = b64encode(b"invalid").decode()
    failed = client.post(
        "/api/v1/inspections/sync", json=invalid_payload, headers=headers
    )
    assert failed.json()["status"] == "failed"
    retry = client.post(
        "/api/v1/inspections/sync", json=invalid_payload, headers=headers
    )
    assert retry.json()["status"] == "failed"
    direct_metadata = dict(payload)
    direct_metadata.pop("image_base64")
    direct_metadata.pop("image_mime_type")
    direct_metadata.pop("image_filename")
    direct_metadata["inspection_uuid"] = str(uuid4())
    direct = client.post(
        "/api/v1/inspections",
        data={"metadata_json": __import__("json").dumps(direct_metadata)},
        files={"file": ("bad.png", b"invalid", "image/png")},
        headers=headers,
    )
    assert direct.status_code == 422
    outside_payload = dict(payload)
    outside_payload["inspection_uuid"] = str(uuid4())
    outside_payload["work_id"] = str(outside.id)
    unauthorized = client.post(
        "/api/v1/inspections/sync", json=outside_payload, headers=headers
    )
    assert unauthorized.status_code == 403
    mismatch_payload = dict(payload)
    mismatch_payload["inspection_uuid"] = str(uuid4())
    mismatch_payload["user_id"] = str(other.id)
    mismatch = client.post(
        "/api/v1/inspections/sync", json=mismatch_payload, headers=headers
    )
    assert mismatch.status_code == 403
    status = client.get(
        "/api/v1/sync/status",
        params={"request_uuid": str(inspection_uuid)},
        headers=headers,
    )
    assert status.status_code == 200
    assert status.json()[0]["status"] == "synced"
    db.close()
