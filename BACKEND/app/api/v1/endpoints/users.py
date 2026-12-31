from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.users import UserCreate, UserListResponse, UserResponse, UserUpdate
from app.security.authorization import AuthenticatedUser, get_current_user, require_permission
from app.services.users import UserService

router = APIRouter()


@router.post("", response_model=UserResponse)
def create_user(
    data: UserCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("users.create"))],
) -> UserResponse:
    return UserResponse.model_validate(
        UserService(db).create(data, current.user),
        from_attributes=True,
    )


@router.get("", response_model=UserListResponse)
def list_users(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("users.read"))],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> UserListResponse:
    users, total = UserService(db).list_users(current.user, skip, limit)
    return UserListResponse(
        items=[UserResponse.model_validate(item, from_attributes=True) for item in users],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("users.read"))],
) -> UserResponse:
    return UserResponse.model_validate(UserService(db).get(user_id, current.user), from_attributes=True)


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: UUID,
    data: UserUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[AuthenticatedUser, Depends(require_permission("users.update"))],
) -> UserResponse:
    return UserResponse.model_validate(
        UserService(db).update(user_id, current.user, data), from_attributes=True
    )
