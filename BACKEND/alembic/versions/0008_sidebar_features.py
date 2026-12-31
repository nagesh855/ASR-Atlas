"""Add sidebar feature backend models.

Revision ID: 0008_sidebar_features
Revises: 0007_review_workflow
Create Date: 2026-12-31
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from geoalchemy2 import Geometry

revision = "0008_sidebar_features"
down_revision = "0007_review_workflow"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_settings",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("key", sa.String(length=128), nullable=False),
        sa.Column("value", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id", name="pk_user_settings"),
        sa.UniqueConstraint("user_id", "key", name="uq_user_setting_key"),
    )
    op.create_index("ix_user_settings_user_id", "user_settings", ["user_id"])

    op.create_table(
        "field_location_updates",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("work_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("device_uuid", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("device_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("server_receipt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("gps_accuracy_meters", sa.Numeric(8, 2), nullable=True),
        sa.Column("geom", Geometry("POINT", srid=4326), nullable=False),
        sa.Column("source", sa.String(length=16), server_default="live", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["work_id"], ["works.id"]),
        sa.PrimaryKeyConstraint("id", name="pk_field_location_updates"),
    )
    op.create_index("ix_field_location_updates_user_id", "field_location_updates", ["user_id"])
    op.create_index("ix_field_location_updates_work_id", "field_location_updates", ["work_id"])
    op.create_index("ix_field_location_updates_device_uuid", "field_location_updates", ["device_uuid"])
    op.create_index("ix_field_location_updates_device_timestamp", "field_location_updates", ["device_timestamp"])
    op.create_index("ix_field_location_updates_server_receipt_at", "field_location_updates", ["server_receipt_at"])
    op.create_index(
        "ix_field_location_updates_geom",
        "field_location_updates",
        ["geom"],
        postgresql_using="gist",
    )

    op.create_table(
        "weekly_camera_captures",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("work_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column("device_uuid", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("device_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("server_receipt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("capture_source", sa.String(length=16), server_default="live_camera", nullable=False),
        sa.Column("storage_uri", sa.Text(), nullable=False),
        sa.Column("checksum", sa.String(length=64), nullable=False),
        sa.Column("image_mime_type", sa.String(length=64), nullable=False),
        sa.Column("image_size_bytes", sa.Integer(), nullable=False),
        sa.Column("image_width", sa.Integer(), nullable=False),
        sa.Column("image_height", sa.Integer(), nullable=False),
        sa.Column("geom", Geometry("POINT", srid=4326), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["work_id"], ["works.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id", name="pk_weekly_camera_captures"),
        sa.UniqueConstraint("work_id", "week_start", name="uq_weekly_camera_work_week"),
    )
    op.create_index("ix_weekly_camera_captures_work_id", "weekly_camera_captures", ["work_id"])
    op.create_index("ix_weekly_camera_captures_user_id", "weekly_camera_captures", ["user_id"])
    op.create_index("ix_weekly_camera_captures_week_start", "weekly_camera_captures", ["week_start"])
    op.create_index(
        "ix_weekly_camera_captures_geom",
        "weekly_camera_captures",
        ["geom"],
        postgresql_using="gist",
    )

    op.create_table(
        "water_jjm_assets",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("asset_type", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="active", nullable=False),
        sa.Column("mandal_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("gram_panchayat_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("habitation_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("work_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("properties", postgresql.JSONB(), nullable=True),
        sa.Column("geom", Geometry("POINT", srid=4326), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["mandal_id"], ["mandals.id"]),
        sa.ForeignKeyConstraint(["gram_panchayat_id"], ["gram_panchayats.id"]),
        sa.ForeignKeyConstraint(["habitation_id"], ["habitations.id"]),
        sa.ForeignKeyConstraint(["work_id"], ["works.id"]),
        sa.PrimaryKeyConstraint("id", name="pk_water_jjm_assets"),
        sa.UniqueConstraint("code", name="uq_water_jjm_assets_code"),
    )
    op.create_index("ix_water_jjm_assets_mandal_id", "water_jjm_assets", ["mandal_id"])
    op.create_index("ix_water_jjm_assets_gram_panchayat_id", "water_jjm_assets", ["gram_panchayat_id"])
    op.create_index("ix_water_jjm_assets_habitation_id", "water_jjm_assets", ["habitation_id"])
    op.create_index("ix_water_jjm_assets_work_id", "water_jjm_assets", ["work_id"])
    op.create_index(
        "ix_water_jjm_assets_geom",
        "water_jjm_assets",
        ["geom"],
        postgresql_using="gist",
    )
    op.add_column(
        "inspection_images",
        sa.Column("quality_information", postgresql.JSONB(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("inspection_images", "quality_information")
    op.drop_index("ix_water_jjm_assets_geom", table_name="water_jjm_assets")
    op.drop_index("ix_weekly_camera_captures_geom", table_name="weekly_camera_captures")
    op.drop_index("ix_field_location_updates_geom", table_name="field_location_updates")
    op.drop_table("water_jjm_assets")
    op.drop_table("weekly_camera_captures")
    op.drop_table("field_location_updates")
    op.drop_table("user_settings")
