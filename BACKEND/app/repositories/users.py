from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: UUID) -> User | None:
        return self.db.get(User, user_id)

    def get_by_identifier(self, identifier: str) -> User | None:
        normalized = identifier.strip().lower()
        statement = select(User).where(
            User.deleted_at.is_(None),
            or_(
                func.lower(User.username) == normalized,
                func.lower(User.email) == normalized,
            ),
        )
        return self.db.scalars(statement).first()

    def list_users(self) -> list[User]:
        statement = select(User).where(User.deleted_at.is_(None)).order_by(User.username)
        return list(self.db.scalars(statement))

    def exists_username(self, username: str) -> bool:
        return bool(
            self.db.scalars(
                select(User.id).where(func.lower(User.username) == username.lower())
            ).first()
        )

    def exists_email(self, email: str) -> bool:
        return bool(
            self.db.scalars(select(User.id).where(func.lower(User.email) == email.lower())).first()
        )
