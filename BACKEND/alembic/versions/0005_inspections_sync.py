"""Add field inspection UUID, server receipt, device, and offline sync schema.

Revision ID: 0005_inspections_sync
Revises: 0004_work_finance
Create Date: 2026-12-31
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0005_inspections_sync"
down_revision = "0004_work_finance"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("inspections", sa.Column("inspection_uuid", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("inspections", sa.Column("device_uuid", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("inspections", sa.Column("device_info", postgresql.JSONB(), nullable=True))
    op.add_column("inspections", sa.Column("device_timestamp", sa.DateTime(timezone=True), nullable=True))
    op.add_column("inspections", sa.Column("server_receipt_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("inspections", sa.Column("payload_hash", sa.String(length=64), nullable=True))
    op.add_column("inspections", sa.Column("source", sa.String(length=16), server_default="direct", nullable=True))
    op.add_column("inspections", sa.Column("sync_status", sa.String(length=32), server_default="synced", nullable=True))
    op.add_column("inspections", sa.Column("sync_error", sa.Text(), nullable=True))
    op.add_column("inspections", sa.Column("conflict_detected", sa.Boolean(), server_default="false", nullable=True))

    op.execute("UPDATE inspections SET inspection_uuid = gen_random_uuid() WHERE inspection_uuid IS NULL")
    op.execute("UPDATE inspections SET device_timestamp = inspection_date WHERE device_timestamp IS NULL")
    op.execute("UPDATE inspections SET server_receipt_at = created_at WHERE server_receipt_at IS NULL")
    op.execute("UPDATE inspections SET payload_hash = md5(id::text) WHERE payload_hash IS NULL")
    op.execute("UPDATE inspections SET source = 'direct' WHERE source IS NULL")
    op.execute("UPDATE inspections SET sync_status = 'synced' WHERE sync_status IS NULL")
    op.execute("UPDATE inspections SET conflict_detected = false WHERE conflict_detected IS NULL")
    op.alter_column("inspections", "inspection_uuid", nullable=False)
    op.alter_column("inspections", "device_timestamp", nullable=False)
    op.alter_column("inspections", "server_receipt_at", nullable=False)
    op.alter_column("inspections", "payload_hash", nullable=False)
    op.alter_column("inspections", "source", nullable=False)
    op.alter_column("inspections", "sync_status", nullable=False)
    op.alter_column("inspections", "conflict_detected", nullable=False)
    op.create_unique_constraint("uq_inspections_inspection_uuid", "inspections", ["inspection_uuid"])
    op.create_index("ix_inspections_inspection_uuid", "inspections", ["inspection_uuid"])
    op.create_index("ix_inspections_device_uuid", "inspections", ["device_uuid"])
    op.create_index("ix_inspections_device_timestamp", "inspections", ["device_timestamp"])
    op.create_index("ix_inspections_server_receipt_at", "inspections", ["server_receipt_at"])
    op.create_index("ix_inspections_payload_hash", "inspections", ["payload_hash"])

    op.add_column("inspection_images", sa.Column("original_filename", sa.String(length=255), nullable=True))
    op.add_column("inspection_images", sa.Column("image_mime_type", sa.String(length=64), nullable=True))
    op.add_column("inspection_images", sa.Column("image_size_bytes", sa.Integer(), nullable=True))
    op.add_column("inspection_images", sa.Column("image_width", sa.Integer(), nullable=True))
    op.add_column("inspection_images", sa.Column("image_height", sa.Integer(), nullable=True))

    op.add_column("device_registrations", sa.Column("device_info", postgresql.JSONB(), nullable=True))
    op.add_column("device_registrations", sa.Column("registered_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("device_registrations", sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True))
    op.execute("UPDATE device_registrations SET registered_at = created_at WHERE registered_at IS NULL")
    op.alter_column("device_registrations", "registered_at", nullable=False)

    op.add_column("sync_records", sa.Column("inspection_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("sync_records", sa.Column("payload_hash", sa.String(length=64), nullable=True))
    op.add_column("sync_records", sa.Column("server_receipt_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("sync_records", sa.Column("attempt_count", sa.Integer(), server_default="0", nullable=True))
    op.add_column("sync_records", sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("sync_records", sa.Column("last_error", sa.Text(), nullable=True))
    op.add_column("sync_records", sa.Column("conflict_detected", sa.Boolean(), server_default="false", nullable=True))
    op.execute("UPDATE sync_records SET payload_hash = md5(id::text) WHERE payload_hash IS NULL")
    op.execute("UPDATE sync_records SET attempt_count = 0 WHERE attempt_count IS NULL")
    op.execute("UPDATE sync_records SET conflict_detected = false WHERE conflict_detected IS NULL")
    op.execute("UPDATE sync_records SET server_receipt_at = created_at WHERE server_receipt_at IS NULL")
    op.alter_column("sync_records", "payload_hash", nullable=False)
    op.alter_column("sync_records", "attempt_count", nullable=False)
    op.alter_column("sync_records", "conflict_detected", nullable=False)
    op.create_foreign_key(
        "fk_sync_records_inspection_id_inspections",
        "sync_records",
        "inspections",
        ["inspection_id"],
        ["id"],
    )
    op.create_index("ix_sync_records_inspection_id", "sync_records", ["inspection_id"])
    op.create_index("ix_sync_records_payload_hash", "sync_records", ["payload_hash"])


def downgrade() -> None:
    op.drop_index("ix_sync_records_payload_hash", table_name="sync_records")
    op.drop_index("ix_sync_records_inspection_id", table_name="sync_records")
    op.drop_constraint("fk_sync_records_inspection_id_inspections", "sync_records")
    op.drop_column("sync_records", "conflict_detected")
    op.drop_column("sync_records", "last_error")
    op.drop_column("sync_records", "last_attempt_at")
    op.drop_column("sync_records", "attempt_count")
    op.drop_column("sync_records", "server_receipt_at")
    op.drop_column("sync_records", "payload_hash")
    op.drop_column("sync_records", "inspection_id")
    op.drop_column("device_registrations", "last_sync_at")
    op.drop_column("device_registrations", "registered_at")
    op.drop_column("device_registrations", "device_info")
    op.drop_column("inspection_images", "image_height")
    op.drop_column("inspection_images", "image_width")
    op.drop_column("inspection_images", "image_size_bytes")
    op.drop_column("inspection_images", "image_mime_type")
    op.drop_column("inspection_images", "original_filename")
    op.drop_index("ix_inspections_payload_hash", table_name="inspections")
    op.drop_index("ix_inspections_server_receipt_at", table_name="inspections")
    op.drop_index("ix_inspections_device_timestamp", table_name="inspections")
    op.drop_index("ix_inspections_device_uuid", table_name="inspections")
    op.drop_index("ix_inspections_inspection_uuid", table_name="inspections")
    op.drop_constraint("uq_inspections_inspection_uuid", "inspections")
    op.drop_column("inspections", "conflict_detected")
    op.drop_column("inspections", "sync_error")
    op.drop_column("inspections", "sync_status")
    op.drop_column("inspections", "source")
    op.drop_column("inspections", "payload_hash")
    op.drop_column("inspections", "server_receipt_at")
    op.drop_column("inspections", "device_timestamp")
    op.drop_column("inspections", "device_info")
    op.drop_column("inspections", "device_uuid")
    op.drop_column("inspections", "inspection_uuid")
