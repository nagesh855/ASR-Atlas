from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import (
    GramPanchayat,
    Habitation,
    Jurisdiction,
    Mandal,
    Role,
    User,
    UserJurisdictionAssignment,
)
from app.repositories.users import UserRepository
from app.schemas.users import JurisdictionAssignmentCreate, UserCreate, UserUpdate
from app.security.jurisdiction import user_has_jurisdiction_access
from app.security.gis_scope import allowed_scope_ids
from app.security.passwords import hash_password


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def _validate_scope(
        self,
        scope: JurisdictionAssignmentCreate,
        current_user: User,
    ) -> None:
        selected = [
            scope.jurisdiction_id,
            scope.mandal_id,
            scope.gram_panchayat_id,
            scope.habitation_id,
        ]
        if sum(value is not None for value in selected) != 1:
            raise HTTPException(status_code=422, detail="Exactly one jurisdiction scope is required")
        model = {
            "district": (Jurisdiction, scope.jurisdiction_id),
            "mandal": (Mandal, scope.mandal_id),
            "gram_panchayat": (GramPanchayat, scope.gram_panchayat_id),
            "habitation": (Habitation, scope.habitation_id),
        }.get(scope.scope_type)
        if model is None or self.db.get(model[0], model[1]) is None:
            raise HTTPException(status_code=422, detail="Invalid jurisdiction scope")
        if current_user.role.code == "super_admin":
            return
        scope_ids = allowed_scope_ids(self.db, current_user)
        target_id = {
            "district": scope.jurisdiction_id,
            "mandal": scope.mandal_id,
            "gram_panchayat": scope.gram_panchayat_id,
            "habitation": scope.habitation_id,
        }[scope.scope_type]
        if target_id not in scope_ids[scope.scope_type]:
            raise HTTPException(status_code=403, detail="Jurisdiction outside your scope")

    def _assignment(
        self,
        user_id: UUID,
        scope: JurisdictionAssignmentCreate,
        current_user: User,
    ) -> UserJurisdictionAssignment:
        self._validate_scope(scope, current_user)
        return UserJurisdictionAssignment(
            user_id=user_id,
            scope_type=scope.scope_type,
            jurisdiction_id=scope.jurisdiction_id,
            mandal_id=scope.mandal_id,
            gram_panchayat_id=scope.gram_panchayat_id,
            habitation_id=scope.habitation_id,
        )

    def create(self, data: UserCreate, current_user: User) -> User:
        if self.users.exists_username(data.username):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username exists")
        if data.email and self.users.exists_email(data.email):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email exists")
        role = self.db.get(Role, data.role_id)
        if role is None or role.deleted_at is not None:
            raise HTTPException(status_code=422, detail="Invalid role")
        if role.code == "super_admin" and current_user.role.code != "super_admin":
            raise HTTPException(status_code=403, detail="Cannot assign super admin role")
        user = User(
            username=data.username,
            email=data.email,
            password_hash=hash_password(data.password),
            full_name=data.full_name,
            mobile_number=data.mobile_number,
            role_id=data.role_id,
            is_active=data.is_active,
            password_changed_at=datetime.now(UTC),
        )
        self.db.add(user)
        self.db.flush()
        for scope in data.jurisdiction_assignments:
            self.db.add(self._assignment(user.id, scope, current_user))
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="User uniqueness conflict") from exc
        self.db.refresh(user)
        return user

    def list_users(self, current_user: User, skip: int, limit: int) -> tuple[list[User], int]:
        users = self.users.list_users()
        if current_user.role.code != "super_admin":
            users = [
                target
                for target in users
                if user_has_jurisdiction_access(self.db, current_user, target)
            ]
        total = len(users)
        return users[skip : skip + limit], total

    def get(self, user_id: UUID, current_user: User) -> User:
        target = self.users.get_by_id(user_id)
        if target is None or target.deleted_at is not None:
            raise HTTPException(status_code=404, detail="User not found")
        if current_user.role.code != "super_admin" and not user_has_jurisdiction_access(
            self.db, current_user, target
        ):
            raise HTTPException(status_code=403, detail="User outside your jurisdiction")
        return target

    def update(self, user_id: UUID, current_user: User, data: UserUpdate) -> User:
        target = self.get(user_id, current_user)
        values = data.model_dump(exclude_unset=True)
        if "password" in values:
            password = values.pop("password")
            if password:
                target.password_hash = hash_password(password)
                target.password_changed_at = datetime.now(UTC)
        if "role_id" in values:
            role = self.db.get(Role, values["role_id"])
            if role is None or role.deleted_at is not None:
                raise HTTPException(status_code=422, detail="Invalid role")
            if role.code == "super_admin" and current_user.role.code != "super_admin":
                raise HTTPException(status_code=403, detail="Cannot assign super admin role")
        if "jurisdiction_assignments" in values:
            scopes = values.pop("jurisdiction_assignments")
            now = datetime.now(UTC)
            for assignment in target.jurisdiction_assignments:
                assignment.deleted_at = now
            for scope_data in scopes:
                scope = JurisdictionAssignmentCreate.model_validate(scope_data)
                self.db.add(self._assignment(target.id, scope, current_user))
        for key, value in values.items():
            setattr(target, key, value)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="User uniqueness conflict") from exc
        self.db.refresh(target)
        return target
