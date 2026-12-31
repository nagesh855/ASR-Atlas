import os
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Permission, Role, RolePermission, User
from app.db.session import get_sessionmaker
from app.security.passwords import hash_password


ROLES = {
    "super_admin": "Super Admin",
    "district_officer": "District Officer",
    "executive_engineer": "Executive Engineer",
    "deputy_executive_engineer": "Deputy Executive Engineer",
    "assistant_executive_engineer": "Assistant Executive Engineer",
    "assistant_engineer": "Assistant Engineer",
    "field_engineer": "Field Engineer",
    "authorized_viewer": "Authorized Viewer",
}

PERMISSIONS = {
    "users.create": "Create users",
    "users.read": "Read users",
    "users.update": "Update users",
    "roles.read": "Read roles",
    "permissions.read": "Read permissions",
    "works.create": "Create works",
    "works.read": "Read works",
    "works.update": "Update works",
    "contractors.create": "Create contractors",
    "contractors.read": "Read contractors",
    "contractors.update": "Update contractors",
    "officers.create": "Create officers",
    "officers.read": "Read officers",
    "officers.update": "Update officers",
    "finance.read": "Read finance",
    "finance.update": "Update finance",
    "inspections.submit": "Submit inspections",
    "inspections.read": "Read inspections",
    "devices.register": "Register devices",
    "sync.read": "Read sync status",
    "departments.read": "Read departments",
    "departments.update": "Update departments",
    "water_jjm.read": "Read Water/JJM",
    "water_jjm.update": "Update Water/JJM",
    "tracking.submit": "Submit live tracking",
    "tracking.read": "Read live tracking",
    "weekly_camera.submit": "Submit weekly camera",
    "weekly_camera.read": "Read weekly camera",
    "reports.generate": "Generate reports",
    "reports.read": "Read reports",
    "audit.read": "Read audit logs",
    "ai.compare": "Run AI comparison",
    "ai.read": "Read AI comparison",
    "reviews.read": "Read reviews",
    "reviews.decide": "Make review decisions",
    "gis.import": "Import GIS data",
    "gis.read": "Read GIS data",
    "gis.export": "Export GIS data",
}


def get_or_create_role(db: Session, code: str, name: str) -> Role:
    role = db.scalars(select(Role).where(Role.code == code)).first()
    if role is None:
        role = Role(code=code, name=name)
        db.add(role)
        db.flush()
    return role


def get_or_create_permission(db: Session, code: str, name: str) -> Permission:
    permission = db.scalars(select(Permission).where(Permission.code == code)).first()
    if permission is None:
        permission = Permission(code=code, name=name)
        db.add(permission)
        db.flush()
    return permission


def main() -> None:
    username = os.getenv("BOOTSTRAP_ADMIN_USERNAME")
    email = os.getenv("BOOTSTRAP_ADMIN_EMAIL")
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD")
    full_name = os.getenv("BOOTSTRAP_ADMIN_FULL_NAME", "ASR ATLAS Super Admin")
    if not username or not email or not password:
        raise RuntimeError(
            "Set BOOTSTRAP_ADMIN_USERNAME, BOOTSTRAP_ADMIN_EMAIL and "
            "BOOTSTRAP_ADMIN_PASSWORD"
        )
    db = get_sessionmaker()()
    try:
        roles = {code: get_or_create_role(db, code, name) for code, name in ROLES.items()}
        permissions = {
            code: get_or_create_permission(db, code, name)
            for code, name in PERMISSIONS.items()
        }
        for role in roles.values():
            role_permissions = {
                row.permission_id
                for row in db.scalars(
                    select(RolePermission).where(RolePermission.role_id == role.id)
                )
            }
            if role.code == "super_admin":
                selected = permissions.values()
            elif role.code == "district_officer":
                selected = [
                    permissions["users.create"],
                    permissions["users.read"],
                    permissions["users.update"],
                    permissions["roles.read"],
                    permissions["permissions.read"],
                    permissions["works.create"],
                    permissions["works.read"],
                    permissions["works.update"],
                    permissions["contractors.create"],
                    permissions["contractors.read"],
                    permissions["contractors.update"],
                    permissions["officers.create"],
                    permissions["officers.read"],
                    permissions["officers.update"],
                    permissions["finance.read"],
                    permissions["finance.update"],
                    permissions["inspections.submit"],
                    permissions["inspections.read"],
                    permissions["devices.register"],
                    permissions["sync.read"],
                    permissions["departments.read"],
                    permissions["departments.update"],
                    permissions["water_jjm.read"],
                    permissions["water_jjm.update"],
                    permissions["tracking.submit"],
                    permissions["tracking.read"],
                    permissions["weekly_camera.submit"],
                    permissions["weekly_camera.read"],
                    permissions["reports.generate"],
                    permissions["reports.read"],
                    permissions["audit.read"],
                    permissions["ai.compare"],
                    permissions["ai.read"],
                    permissions["reviews.read"],
                    permissions["reviews.decide"],
                    permissions["gis.import"],
                    permissions["gis.read"],
                    permissions["gis.export"],
                ]
            else:
                selected = [
                    permissions["users.read"],
                    permissions["roles.read"],
                    permissions["permissions.read"],
                    permissions["works.read"],
                    permissions["contractors.read"],
                    permissions["officers.read"],
                    permissions["finance.read"],
                    permissions["inspections.read"],
                    permissions["sync.read"],
                    permissions["departments.read"],
                    permissions["water_jjm.read"],
                    permissions["tracking.read"],
                    permissions["weekly_camera.read"],
                    permissions["reports.read"],
                    permissions["ai.read"],
                    permissions["reviews.read"],
                    permissions["gis.read"],
                ]
            for permission in selected:
                if permission.id not in role_permissions:
                    db.add(RolePermission(role_id=role.id, permission_id=permission.id))
        admin = db.scalars(select(User).where(User.username == username)).first()
        if admin is None:
            admin = User(
                username=username,
                email=email,
                password_hash=hash_password(password),
                full_name=full_name,
                role_id=roles["super_admin"].id,
                is_active=True,
                password_changed_at=datetime.now(UTC),
            )
            db.add(admin)
        db.commit()
        print(f"Bootstrap complete: {username}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
