"""Add work management and financial transaction architecture.

Revision ID: 0004_work_finance
Revises: 0003_gis_import
Create Date: 2026-12-31
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_work_finance"
down_revision = "0003_gis_import"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "bills",
        sa.Column("net_passed_amount", sa.Numeric(18, 2), nullable=True),
    )
    op.add_column(
        "bills",
        sa.Column(
            "certified_bill_status",
            sa.String(length=32),
            server_default="uncertified",
            nullable=False,
        ),
    )
    op.add_column(
        "bills",
        sa.Column("certified_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "uncertified_claims",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("work_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("claim_reference", sa.String(length=128), nullable=False),
        sa.Column("claim_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("claim_date", sa.Date(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), server_default="submitted", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["work_id"], ["works.id"]),
        sa.PrimaryKeyConstraint("id", name="pk_uncertified_claims"),
        sa.UniqueConstraint("claim_reference", name="uq_uncertified_claims_claim_reference"),
    )
    op.create_index("ix_uncertified_claims_work_id", "uncertified_claims", ["work_id"])

    op.create_table(
        "work_responsible_officers",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("work_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("officer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("responsibility_type", sa.String(length=64), server_default="responsible", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["work_id"], ["works.id"]),
        sa.ForeignKeyConstraint(["officer_id"], ["officers.id"]),
        sa.PrimaryKeyConstraint("id", name="pk_work_responsible_officers"),
        sa.UniqueConstraint(
            "work_id",
            "officer_id",
            "responsibility_type",
            name="uq_work_responsible_officer",
        ),
    )
    op.create_index("ix_work_responsible_officers_work_id", "work_responsible_officers", ["work_id"])
    op.create_index("ix_work_responsible_officers_officer_id", "work_responsible_officers", ["officer_id"])

    op.create_table(
        "work_extensions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("work_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("extension_reference", sa.String(length=128), nullable=False),
        sa.Column("original_expected_completion_date", sa.Date(), nullable=False),
        sa.Column("revised_expected_completion_date", sa.Date(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("approved_by", sa.String(length=255), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["work_id"], ["works.id"]),
        sa.PrimaryKeyConstraint("id", name="pk_work_extensions"),
        sa.UniqueConstraint("extension_reference", name="uq_work_extensions_extension_reference"),
    )
    op.create_index("ix_work_extensions_work_id", "work_extensions", ["work_id"])

    op.create_table(
        "work_bottlenecks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("work_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("bottleneck_type", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="open", nullable=False),
        sa.Column("identified_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["work_id"], ["works.id"]),
        sa.PrimaryKeyConstraint("id", name="pk_work_bottlenecks"),
    )
    op.create_index("ix_work_bottlenecks_work_id", "work_bottlenecks", ["work_id"])

    op.create_table(
        "work_actions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("work_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("action_owner_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action_owner_name", sa.String(length=255), nullable=True),
        sa.Column("action_description", sa.Text(), nullable=False),
        sa.Column("deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="open", nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["work_id"], ["works.id"]),
        sa.ForeignKeyConstraint(["action_owner_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id", name="pk_work_actions"),
    )
    op.create_index("ix_work_actions_work_id", "work_actions", ["work_id"])
    op.create_index("ix_work_actions_action_owner_user_id", "work_actions", ["action_owner_user_id"])
    op.create_index("ix_work_actions_deadline", "work_actions", ["deadline"])

    op.create_check_constraint(
        "ck_bills_net_passed_amount",
        "bills",
        "net_passed_amount IS NULL OR net_passed_amount >= 0",
    )
    op.create_check_constraint(
        "ck_certified_payments_certified_amount",
        "certified_payments",
        "certified_amount >= 0",
    )
    op.create_check_constraint(
        "ck_uncertified_claims_claim_amount",
        "uncertified_claims",
        "claim_amount >= 0",
    )


def downgrade() -> None:
    op.drop_table("work_actions")
    op.drop_table("work_bottlenecks")
    op.drop_table("work_extensions")
    op.drop_table("work_responsible_officers")
    op.drop_table("uncertified_claims")
    op.drop_constraint("ck_certified_payments_certified_amount", "certified_payments")
    op.drop_constraint("ck_bills_net_passed_amount", "bills")
    op.drop_column("bills", "certified_at")
    op.drop_column("bills", "certified_bill_status")
    op.drop_column("bills", "net_passed_amount")
