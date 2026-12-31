"""Add AI comparison provider, baseline, quality, and viewpoint fields.

Revision ID: 0006_ai_comparison
Revises: 0005_inspections_sync
Create Date: 2026-12-31
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0006_ai_comparison"
down_revision = "0005_inspections_sync"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("inspection_images", sa.Column("perceptual_hash", sa.String(length=64), nullable=True))
    op.add_column("inspection_images", sa.Column("is_baseline", sa.Boolean(), server_default="false", nullable=False))
    op.add_column("inspection_images", sa.Column("baseline_key", sa.String(length=128), nullable=True))
    op.create_index("ix_inspection_images_perceptual_hash", "inspection_images", ["perceptual_hash"])
    op.create_index("ix_inspection_images_is_baseline", "inspection_images", ["is_baseline"])
    op.create_index("ix_inspection_images_baseline_key", "inspection_images", ["baseline_key"])

    op.add_column("ai_comparisons", sa.Column("provider", sa.String(length=32), server_default="local_cv", nullable=False))
    op.add_column("ai_comparisons", sa.Column("comparison_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("ai_comparisons", sa.Column("previous_sha256", sa.String(length=64), nullable=True))
    op.add_column("ai_comparisons", sa.Column("current_sha256", sa.String(length=64), nullable=True))
    op.add_column("ai_comparisons", sa.Column("viewpoint_match", sa.Boolean(), nullable=True))
    op.add_column("ai_comparisons", sa.Column("viewpoint_distance_meters", sa.Numeric(10, 2), nullable=True))
    op.add_column("ai_comparisons", sa.Column("perceptual_hash_distance", sa.Integer(), nullable=True))
    op.add_column("ai_comparisons", sa.Column("inspection_gap_days", sa.Integer(), nullable=True))
    op.execute("UPDATE ai_comparisons SET comparison_at = created_at WHERE comparison_at IS NULL")
    op.alter_column("ai_comparisons", "comparison_at", nullable=False)


def downgrade() -> None:
    op.drop_column("ai_comparisons", "inspection_gap_days")
    op.drop_column("ai_comparisons", "perceptual_hash_distance")
    op.drop_column("ai_comparisons", "viewpoint_distance_meters")
    op.drop_column("ai_comparisons", "viewpoint_match")
    op.drop_column("ai_comparisons", "current_sha256")
    op.drop_column("ai_comparisons", "previous_sha256")
    op.drop_column("ai_comparisons", "comparison_at")
    op.drop_column("ai_comparisons", "provider")
    op.drop_index("ix_inspection_images_baseline_key", table_name="inspection_images")
    op.drop_index("ix_inspection_images_is_baseline", table_name="inspection_images")
    op.drop_index("ix_inspection_images_perceptual_hash", table_name="inspection_images")
    op.drop_column("inspection_images", "baseline_key")
    op.drop_column("inspection_images", "is_baseline")
    op.drop_column("inspection_images", "perceptual_hash")
