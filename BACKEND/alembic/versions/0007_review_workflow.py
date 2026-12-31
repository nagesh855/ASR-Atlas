"""Add inspection review workflow and immutable decision records.

Revision ID: 0007_review_workflow
Revises: 0006_ai_comparison
Create Date: 2026-12-31
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0007_review_workflow"
down_revision = "0006_ai_comparison"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "inspections",
        sa.Column(
            "review_status",
            sa.String(length=32),
            server_default="pending_review",
            nullable=False,
        ),
    )
    op.add_column(
        "inspections",
        sa.Column("correction_deadline", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "inspections",
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "inspections",
        sa.Column("returned_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "inspections",
        sa.Column("resubmission_of_inspection_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "inspections",
        sa.Column("resubmission_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.create_foreign_key(
        "fk_inspections_resubmission_of_inspection_id_inspections",
        "inspections",
        "inspections",
        ["resubmission_of_inspection_id"],
        ["id"],
    )
    op.create_index(
        "ix_inspections_resubmission_of_inspection_id",
        "inspections",
        ["resubmission_of_inspection_id"],
    )
    op.create_index("ix_inspections_review_status", "inspections", ["review_status"])

    op.add_column(
        "review_decisions",
        sa.Column("inspection_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "review_decisions",
        sa.Column("return_reason", sa.Text(), nullable=True),
    )
    op.add_column(
        "review_decisions",
        sa.Column("correction_deadline", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "review_decisions",
        sa.Column("reviewer_comments", sa.Text(), nullable=True),
    )
    op.add_column(
        "review_decisions",
        sa.Column(
            "review_status",
            sa.String(length=32),
            server_default="pending_review",
            nullable=False,
        ),
    )
    op.execute(
        """
        UPDATE review_decisions rd
        SET inspection_id = ac.inspection_id
        FROM ai_comparisons ac
        WHERE rd.comparison_id = ac.id
        """
    )
    op.alter_column("review_decisions", "comparison_id", nullable=True)
    op.alter_column("review_decisions", "inspection_id", nullable=False)
    op.create_foreign_key(
        "fk_review_decisions_inspection_id_inspections",
        "review_decisions",
        "inspections",
        ["inspection_id"],
        ["id"],
    )
    op.create_index(
        "ix_review_decisions_inspection_id",
        "review_decisions",
        ["inspection_id"],
    )
    op.create_check_constraint(
        "ck_review_decisions_decision",
        "review_decisions",
        "decision IN ('accepted', 'returned', 'accepted_ai', 'rejected_ai', "
        "'accepted', 'rejected')",
    )
    op.create_check_constraint(
        "ck_review_decisions_return_reason",
        "review_decisions",
        "(decision != 'returned') OR (return_reason IS NOT NULL AND length(trim(return_reason)) > 0)",
    )
    op.create_check_constraint(
        "ck_review_decisions_correction_deadline",
        "review_decisions",
        "(decision != 'returned') OR correction_deadline IS NOT NULL",
    )


def downgrade() -> None:
    op.drop_constraint("ck_review_decisions_correction_deadline", "review_decisions")
    op.drop_constraint("ck_review_decisions_return_reason", "review_decisions")
    op.drop_constraint("ck_review_decisions_decision", "review_decisions")
    op.drop_index("ix_review_decisions_inspection_id", table_name="review_decisions")
    op.drop_constraint(
        "fk_review_decisions_inspection_id_inspections",
        "review_decisions",
    )
    op.drop_column("review_decisions", "review_status")
    op.drop_column("review_decisions", "reviewer_comments")
    op.drop_column("review_decisions", "correction_deadline")
    op.drop_column("review_decisions", "return_reason")
    op.drop_column("review_decisions", "inspection_id")
    op.alter_column("review_decisions", "comparison_id", nullable=False)
    op.drop_index("ix_inspections_review_status", table_name="inspections")
    op.drop_index(
        "ix_inspections_resubmission_of_inspection_id",
        table_name="inspections",
    )
    op.drop_constraint(
        "fk_inspections_resubmission_of_inspection_id_inspections",
        "inspections",
    )
    op.drop_column("inspections", "resubmission_count")
    op.drop_column("inspections", "resubmission_of_inspection_id")
    op.drop_column("inspections", "returned_at")
    op.drop_column("inspections", "accepted_at")
    op.drop_column("inspections", "correction_deadline")
    op.drop_column("inspections", "review_status")
