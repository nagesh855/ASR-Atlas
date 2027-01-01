"""Add provenance-preserving official GIS source features."""

from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geometry
from sqlalchemy.dialects import postgresql

revision = "0009_official_source_features"
down_revision = "0008_sidebar_features"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "official_source_features",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_filename", sa.String(length=255), nullable=False),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("source_key", sa.String(length=255), nullable=False),
        sa.Column("source_group", sa.String(length=40), nullable=False),
        sa.Column("source_layer", sa.String(length=128), nullable=False),
        sa.Column("source_name", sa.String(length=512), nullable=True),
        sa.Column("source_path", sa.Text(), nullable=True),
        sa.Column("mandal_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("gram_panchayat_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("habitation_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "needs_field_verification",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column("geom", Geometry("GEOMETRY", srid=4326), nullable=True),
        sa.Column("properties", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["mandal_id"], ["mandals.id"]),
        sa.ForeignKeyConstraint(["gram_panchayat_id"], ["gram_panchayats.id"]),
        sa.ForeignKeyConstraint(["habitation_id"], ["habitations.id"]),
        sa.PrimaryKeyConstraint("id", name="pk_official_source_features"),
        sa.UniqueConstraint(
            "source_sha256",
            "source_key",
            name="uq_official_source_feature",
        ),
    )
    op.create_index(
        "ix_official_source_features_source_sha256",
        "official_source_features",
        ["source_sha256"],
    )
    op.create_index(
        "ix_official_source_features_source_group",
        "official_source_features",
        ["source_group"],
    )
    op.create_index(
        "ix_official_source_features_source_layer",
        "official_source_features",
        ["source_layer"],
    )
    op.create_index(
        "ix_official_source_features_mandal_id",
        "official_source_features",
        ["mandal_id"],
    )
    op.create_index(
        "ix_official_source_features_gram_panchayat_id",
        "official_source_features",
        ["gram_panchayat_id"],
    )
    op.create_index(
        "ix_official_source_features_habitation_id",
        "official_source_features",
        ["habitation_id"],
    )
    op.create_index(
        "ix_official_source_features_geom",
        "official_source_features",
        ["geom"],
        postgresql_using="gist",
    )


def downgrade() -> None:
    op.drop_index("ix_official_source_features_geom", table_name="official_source_features")
    op.drop_index(
        "ix_official_source_features_habitation_id",
        table_name="official_source_features",
    )
    op.drop_index(
        "ix_official_source_features_gram_panchayat_id",
        table_name="official_source_features",
    )
    op.drop_index("ix_official_source_features_mandal_id", table_name="official_source_features")
    op.drop_index(
        "ix_official_source_features_source_layer",
        table_name="official_source_features",
    )
    op.drop_index(
        "ix_official_source_features_source_group",
        table_name="official_source_features",
    )
    op.drop_index(
        "ix_official_source_features_source_sha256",
        table_name="official_source_features",
    )
    op.drop_table("official_source_features")
