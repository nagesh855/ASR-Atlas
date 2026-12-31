from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import (
    Jurisdiction,
    Permission,
    Role,
    RolePermission,
    User,
    UserJurisdictionAssignment,
)
from app.main import app
from app.security.passwords import hash_password


def create_role(db: Session, code: str, permission_codes: list[str]) -> Role:
    role = Role(code=code, name=code.replace("_", " ").title())
    db.add(role)
    db.flush()
    for code_value in permission_codes:
        permission = db.scalars(
            __import__("sqlalchemy").select(Permission).where(Permission.code == code_value)
        ).first()
        if permission is None:
            permission = Permission(code=code_value, name=code_value)
            db.add(permission)
            db.flush()
        db.add(RolePermission(role_id=role.id, permission_id=permission.id))
    return role


def create_user(
    db: Session,
    role: Role,
    *,
    username: str,
    password: str = "A-secure-password-123",
    active: bool = True,
) -> User:
    user = User(
        username=username,
        email=f"{username}@example.test",
        password_hash=hash_password(password),
        full_name=username.title(),
        role_id=role.id,
        is_active=active,
    )
    db.add(user)
    db.flush()
    return user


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


def test_valid_login_invalid_password_disabled_and_me(client, session_factory) -> None:
    db = session_factory()
    role = create_role(db, "super_admin", ["users.read", "users.create", "users.update"])
    user = create_user(db, role, username="super")
    disabled = create_user(db, role, username="disabled", active=False)
    db.commit()
    db.close()

    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "super", "password": "A-secure-password-123"},
    )
    assert response.status_code == 200
    access = response.json()["access_token"]
    assert client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"}
    ).status_code == 200
    assert client.post(
        "/api/v1/auth/login",
        json={"identifier": "super", "password": "wrong-password-123"},
    ).status_code == 401
    assert client.post(
        "/api/v1/auth/login",
        json={"identifier": "disabled", "password": "A-secure-password-123"},
    ).status_code == 401
    assert client.get("/api/v1/auth/me").status_code == 401


def test_refresh_rotation_and_logout(client, session_factory) -> None:
    db = session_factory()
    role = create_role(db, "super_admin", [])
    create_user(db, role, username="refresh_user")
    db.commit()
    db.close()
    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "refresh_user", "password": "A-secure-password-123"},
    )
    old_refresh = login.json()["refresh_token"]
    rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert rotated.status_code == 200
    new_refresh = rotated.json()["refresh_token"]
    assert client.post(
        "/api/v1/auth/refresh", json={"refresh_token": old_refresh}
    ).status_code == 401
    second_rotated = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": new_refresh}
    )
    assert second_rotated.status_code == 200
    latest_refresh = second_rotated.json()["refresh_token"]
    assert client.post(
        "/api/v1/auth/logout", json={"refresh_token": latest_refresh}
    ).status_code == 204
    assert client.post(
        "/api/v1/auth/refresh", json={"refresh_token": latest_refresh}
    ).status_code == 401


def test_role_and_jurisdiction_restrictions(client, session_factory) -> None:
    db = session_factory()
    field_role = create_role(db, "field_engineer", [])
    officer_role = create_role(db, "district_officer", ["users.read"])
    field = create_user(db, field_role, username="field")
    officer = create_user(db, officer_role, username="officer")
    district1 = Jurisdiction(code="district1", name="District 1", level="district")
    district2 = Jurisdiction(code="district2", name="District 2", level="district")
    db.add_all([district1, district2])
    db.flush()
    db.add_all(
        [
            UserJurisdictionAssignment(
                user_id=officer.id,
                scope_type="district",
                jurisdiction_id=district1.id,
            ),
            UserJurisdictionAssignment(
                user_id=field.id,
                scope_type="district",
                jurisdiction_id=district1.id,
            ),
        ]
    )
    same = create_user(db, officer_role, username="same")
    outside = create_user(db, officer_role, username="outside")
    db.flush()
    db.add_all(
        [
            UserJurisdictionAssignment(
                user_id=same.id,
                scope_type="district",
                jurisdiction_id=district1.id,
            ),
            UserJurisdictionAssignment(
                user_id=outside.id,
                scope_type="district",
                jurisdiction_id=district2.id,
            ),
        ]
    )
    db.commit()
    officer_id = officer.id
    same_id = same.id
    outside_id = outside.id
    db.close()

    field_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "field", "password": "A-secure-password-123"},
    )
    field_access = field_login.json()["access_token"]
    assert client.get(
        "/api/v1/users", headers={"Authorization": f"Bearer {field_access}"}
    ).status_code == 403
    officer_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "officer", "password": "A-secure-password-123"},
    )
    officer_access = officer_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {officer_access}"}
    assert client.get(f"/api/v1/users/{same_id}", headers=headers).status_code == 200
    assert client.get(f"/api/v1/users/{outside_id}", headers=headers).status_code == 403


def test_user_role_escalation_blocked(client, session_factory) -> None:
    db = session_factory()
    district_role = create_role(db, "district_officer", ["users.create"])
    super_role = create_role(db, "super_admin", [])
    district = create_user(db, district_role, username="district_create")
    db.commit()
    db.close()
    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "district_create", "password": "A-secure-password-123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    response = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "username": "escalated",
            "email": "escalated@example.test",
            "password": "A-secure-password-123",
            "full_name": "Escalated",
            "role_id": str(super_role.id),
            "is_active": True,
            "jurisdiction_assignments": [],
        },
    )
    assert response.status_code == 403
