"""Add authentication and jurisdiction authorization schema.

Revision ID: 0002_authentication
Revises: 0001_initial
Create Date: 2026-12-31
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_authentication"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    return name in sa.inspect(op.get_bind()).get_table_names()


def _has_column(table: str, column: str) -> bool:
    return column in {
        item["name"] for item in sa.inspect(op.get_bind()).get_columns(table)
    }


def _has_index(table: str, index: str) -> bool:
    return index in {
        item["name"] for item in sa.inspect(op.get_bind()).get_indexes(table)
    }


def upgrade() -> None:
    for name, column in [
        ("password_hash", sa.Text()),
        ("failed_login_count", sa.Integer(),),
        ("locked_until", sa.DateTime(timezone=True)),
        ("last_login_at", sa.DateTime(timezone=True)),
        ("password_changed_at", sa.DateTime(timezone=True)),
    ]:
        if not _has_column("users", name):
            kwargs = {"server_default": "0"} if name == "failed_login_count" else {}
            nullable = name != "failed_login_count"
            op.add_column(
                "users",
                sa.Column(name, column, nullable=nullable, **kwargs),
            )

    if not _has_table("user_jurisdiction_assignments"):
        op.create_table(
            "user_jurisdiction_assignments",
            sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("scope_type", sa.String(length=32), nullable=False),
            sa.Column("jurisdiction_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("mandal_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("gram_panchayat_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("habitation_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
            sa.CheckConstraint(
                "scope_type IN ('district', 'mandal', 'gram_panchayat', 'habitation')",
                name="ck_user_jurisdiction_assignments_jurisdiction_scope_type",
            ),
            sa.CheckConstraint(
                "(scope_type = 'district' AND jurisdiction_id IS NOT NULL "
                "AND mandal_id IS NULL AND gram_panchayat_id IS NULL AND habitation_id IS NULL)"
                " OR (scope_type = 'mandal' AND mandal_id IS NOT NULL "
                "AND jurisdiction_id IS NULL AND gram_panchayat_id IS NULL "
                "AND habitation_id IS NULL)"
                " OR (scope_type = 'gram_panchayat' AND gram_panchayat_id IS NOT NULL "
                "AND jurisdiction_id IS NULL AND mandal_id IS NULL AND habitation_id IS NULL)"
                " OR (scope_type = 'habitation' AND habitation_id IS NOT NULL "
                "AND jurisdiction_id IS NULL AND mandal_id IS NULL "
                "AND gram_panchayat_id IS NULL)",
                name="ck_user_jurisdiction_assignments_jurisdiction_scope_exactly_one",
            ),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.ForeignKeyConstraint(["jurisdiction_id"], ["jurisdictions.id"]),
            sa.ForeignKeyConstraint(["mandal_id"], ["mandals.id"]),
            sa.ForeignKeyConstraint(["gram_panchayat_id"], ["gram_panchayats.id"]),
            sa.ForeignKeyConstraint(["habitation_id"], ["habitations.id"]),
            sa.PrimaryKeyConstraint("id", name="pk_user_jurisdiction_assignments"),
            sa.UniqueConstraint(
                "user_id",
                "scope_type",
                "jurisdiction_id",
                "mandal_id",
                "gram_panchayat_id",
                "habitation_id",
                name="uq_user_scope",
            ),
        )
    if not _has_index("user_jurisdiction_assignments", "ix_user_jurisdiction_assignments_user_id"):
        op.create_index(
            "ix_user_jurisdiction_assignments_user_id",
            "user_jurisdiction_assignments",
            ["user_id"],
        )

    if not _has_table("refresh_tokens"):
        op.create_table(
            "refresh_tokens",
            sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("jti", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("token_hash", sa.String(length=128), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("replaced_by_jti", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id", name="pk_refresh_tokens"),
            sa.UniqueConstraint("jti", name="uq_refresh_tokens_jti"),
            sa.UniqueConstraint("token_hash", name="uq_refresh_tokens_token_hash"),
        )
    if not _has_index("refresh_tokens", "ix_refresh_tokens_user_id"):
        op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    if not _has_index("refresh_tokens", "ix_refresh_tokens_expires_at"):
        op.create_index("ix_refresh_tokens_expires_at", "refresh_tokens", ["expires_at"])

    if not _has_table("password_reset_tokens"):
        op.create_table(
            "password_reset_tokens",
            sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("token_hash", sa.String(length=128), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id", name="pk_password_reset_tokens"),
            sa.UniqueConstraint("token_hash", name="uq_password_reset_tokens_token_hash"),
        )
    if not _has_index("password_reset_tokens", "ix_password_reset_tokens_user_id"):
        op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])
    if not _has_index("password_reset_tokens", "ix_password_reset_tokens_expires_at"):
        op.create_index("ix_password_reset_tokens_expires_at", "password_reset_tokens", ["expires_at"])


def downgrade() -> None:
    if _has_table("password_reset_tokens"):
        op.drop_table("password_reset_tokens")
    if _has_table("refresh_tokens"):
        op.drop_table("refresh_tokens")
    if _has_table("user_jurisdiction_assignments"):
        op.drop_table("user_jurisdiction_assignments")
    for name in [
        "password_changed_at",
        "last_login_at",
        "locked_until",
        "failed_login_count",
        "password_hash",
    ]:
        if _has_column("users", name):
            op.drop_column("users", name)
