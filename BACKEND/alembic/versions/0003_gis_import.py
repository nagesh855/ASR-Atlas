"""Add GIS import history and habitation classification fields.

Revision ID: 0003_gis_import
Revises: 0002_authentication
Create Date: 2026-12-31
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_gis_import"
down_revision = "0002_authentication"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "habitations",
        sa.Column("no_linked_work", sa.Boolean(), server_default="false", nullable=False),
    )
    op.add_column(
        "habitations",
        sa.Column("no_road_work", sa.Boolean(), server_default="false", nullable=False),
    )
    op.add_column(
        "habitations",
        sa.Column("suspected_no_road", sa.Boolean(), server_default="false", nullable=False),
    )
    op.create_table(
        "import_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_filename", sa.String(length=255), nullable=False),
        sa.Column("source_format", sa.String(length=16), nullable=False),
        sa.Column("target_entity", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="pending", nullable=False),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("rows_total", sa.Integer(), server_default="0", nullable=False),
        sa.Column("rows_imported", sa.Integer(), server_default="0", nullable=False),
        sa.Column("rows_rejected", sa.Integer(), server_default="0", nullable=False),
        sa.Column("errors", postgresql.JSONB(), nullable=True),
        sa.Column("summary", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'validated', 'completed', 'failed', 'rejected')",
            name="ck_import_records_import_status",
        ),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id", name="pk_import_records"),
    )
    op.create_index("ix_import_records_source_sha256", "import_records", ["source_sha256"])
    op.create_index("ix_import_records_actor_user_id", "import_records", ["actor_user_id"])


def downgrade() -> None:
    op.drop_table("import_records")
    op.drop_column("habitations", "suspected_no_road")
    op.drop_column("habitations", "no_road_work")
    op.drop_column("habitations", "no_linked_work")
