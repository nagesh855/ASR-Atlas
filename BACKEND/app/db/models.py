from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)



from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Role(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "roles"
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text)
    users: Mapped[list[User]] = relationship(back_populates="role")
    permissions: Mapped[list[Permission]] = relationship(
        secondary="role_permissions", back_populates="roles"
    )


class Permission(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "permissions"
    code: Mapped[str] = mapped_column(String(128), unique=True)
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text)
    roles: Mapped[list[Role]] = relationship(
        secondary="role_permissions", back_populates="permissions"
    )


class RolePermission(Base):
    __tablename__ = "role_permissions"
    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id"), primary_key=True)
    permission_id: Mapped[UUID] = mapped_column(ForeignKey("permissions.id"), primary_key=True)


class UserJurisdictionAssignment(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base
):
    __tablename__ = "user_jurisdiction_assignments"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    scope_type: Mapped[str] = mapped_column(String(32))
    jurisdiction_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("jurisdictions.id"), index=True
    )
    mandal_id: Mapped[UUID | None] = mapped_column(ForeignKey("mandals.id"), index=True)
    gram_panchayat_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("gram_panchayats.id"), index=True
    )
    habitation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("habitations.id"), index=True
    )
    user: Mapped[User] = relationship(back_populates="jurisdiction_assignments")
    jurisdiction: Mapped[Jurisdiction | None] = relationship()
    mandal: Mapped[Mandal | None] = relationship()
    gram_panchayat: Mapped[GramPanchayat | None] = relationship()
    habitation: Mapped[Habitation | None] = relationship()
    __table_args__ = (
        CheckConstraint(
            "scope_type IN ('district', 'mandal', 'gram_panchayat', 'habitation')",
            name="jurisdiction_scope_type",
        ),
        CheckConstraint(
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
            name="jurisdiction_scope_exactly_one",
        ),
        UniqueConstraint(
            "user_id",
            "scope_type",
            "jurisdiction_id",
            "mandal_id",
            "gram_panchayat_id",
            "habitation_id",
            name="uq_user_scope",
        ),
    )


class User(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "users"
    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id"), index=True)
    username: Mapped[str] = mapped_column(String(128), unique=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True)
    full_name: Mapped[str] = mapped_column(String(255))
    mobile_number: Mapped[str | None] = mapped_column(String(20), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    password_hash: Mapped[str | None] = mapped_column(Text)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    role: Mapped[Role] = relationship(back_populates="users")
    officer: Mapped[Officer | None] = relationship(back_populates="user", uselist=False)
    device_registrations: Mapped[list[DeviceRegistration]] = relationship(back_populates="user")
    notifications: Mapped[list[Notification]] = relationship(back_populates="user")
    audit_logs: Mapped[list[AuditLog]] = relationship(back_populates="actor")
    jurisdiction_assignments: Mapped[list[UserJurisdictionAssignment]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    refresh_tokens: Mapped[list[RefreshToken]] = relationship(back_populates="user")
    password_reset_tokens: Mapped[list[PasswordResetToken]] = relationship(
        back_populates="user"
    )
    settings: Mapped[list[UserSetting]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    field_locations: Mapped[list[FieldLocationUpdate]] = relationship(
        back_populates="user"
    )
    weekly_camera_captures: Mapped[list[WeeklyCameraCapture]] = relationship(
        back_populates="user"
    )

    @property
    def role_code(self) -> str:
        return self.role.code


class Jurisdiction(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "jurisdictions"
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    level: Mapped[str] = mapped_column(String(32))
    parent_id: Mapped[UUID | None] = mapped_column(ForeignKey("jurisdictions.id"), index=True)
    geom: Mapped[object | None] = mapped_column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=True)
    )
    parent: Mapped[Jurisdiction | None] = relationship(remote_side="Jurisdiction.id")
    mandals: Mapped[list[Mandal]] = relationship(back_populates="jurisdiction")


class Mandal(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "mandals"
    jurisdiction_id: Mapped[UUID] = mapped_column(ForeignKey("jurisdictions.id"), index=True)
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    geom: Mapped[object | None] = mapped_column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=True)
    )
    jurisdiction: Mapped[Jurisdiction] = relationship(back_populates="mandals")
    gram_panchayats: Mapped[list[GramPanchayat]] = relationship(back_populates="mandal")
    works: Mapped[list[Work]] = relationship(back_populates="mandal")


class GramPanchayat(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "gram_panchayats"
    mandal_id: Mapped[UUID] = mapped_column(ForeignKey("mandals.id"), index=True)
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    geom: Mapped[object | None] = mapped_column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=True)
    )
    mandal: Mapped[Mandal] = relationship(back_populates="gram_panchayats")
    habitations: Mapped[list[Habitation]] = relationship(back_populates="gram_panchayat")
    works: Mapped[list[Work]] = relationship(back_populates="gram_panchayat")


class Habitation(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "habitations"
    gram_panchayat_id: Mapped[UUID] = mapped_column(
        ForeignKey("gram_panchayats.id"), index=True
    )
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    doli_status: Mapped[str | None] = mapped_column(String(32))
    no_linked_work: Mapped[bool] = mapped_column(Boolean, default=False)
    no_road_work: Mapped[bool] = mapped_column(Boolean, default=False)
    suspected_no_road: Mapped[bool] = mapped_column(Boolean, default=False)
    geom: Mapped[object | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=True)
    )
    gram_panchayat: Mapped[GramPanchayat] = relationship(back_populates="habitations")
    works: Mapped[list[Work]] = relationship(back_populates="habitation")


class Road(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "roads"
    mandal_id: Mapped[UUID | None] = mapped_column(ForeignKey("mandals.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    road_type: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), default="active")
    geom: Mapped[object] = mapped_column(
        Geometry("LINESTRING", srid=4326, spatial_index=True)
    )
    properties: Mapped[dict | None] = mapped_column(JSONB)
    mandal: Mapped[Mandal | None] = relationship()


class Building(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "buildings"
    mandal_id: Mapped[UUID | None] = mapped_column(ForeignKey("mandals.id"), index=True)
    gram_panchayat_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("gram_panchayats.id"), index=True
    )
    habitation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("habitations.id"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))
    building_type: Mapped[str | None] = mapped_column(String(64))
    geom: Mapped[object] = mapped_column(Geometry("POINT", srid=4326, spatial_index=True))
    properties: Mapped[dict | None] = mapped_column(JSONB)


class Structure(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "structures"
    mandal_id: Mapped[UUID | None] = mapped_column(ForeignKey("mandals.id"), index=True)
    gram_panchayat_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("gram_panchayats.id"), index=True
    )
    habitation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("habitations.id"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))
    structure_type: Mapped[str | None] = mapped_column(String(64))
    geom: Mapped[object] = mapped_column(Geometry("POINT", srid=4326, spatial_index=True))
    properties: Mapped[dict | None] = mapped_column(JSONB)


class ImportRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "import_records"
    source_filename: Mapped[str] = mapped_column(String(255))
    source_format: Mapped[str] = mapped_column(String(16))
    target_entity: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), default="pending")
    actor_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    source_sha256: Mapped[str] = mapped_column(String(64), index=True)
    rows_total: Mapped[int] = mapped_column(Integer, default=0)
    rows_imported: Mapped[int] = mapped_column(Integer, default=0)
    rows_rejected: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[list | None] = mapped_column(JSONB)
    summary: Mapped[dict | None] = mapped_column(JSONB)
    actor: Mapped[User | None] = relationship()
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'validated', 'completed', 'failed', 'rejected')",
            name="import_status",
        ),
    )


class OfficialSourceFeature(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "official_source_features"
    source_filename: Mapped[str] = mapped_column(String(255))
    source_sha256: Mapped[str] = mapped_column(String(64), index=True)
    source_key: Mapped[str] = mapped_column(String(255))
    source_group: Mapped[str] = mapped_column(String(40), index=True)
    source_layer: Mapped[str] = mapped_column(String(128), index=True)
    source_name: Mapped[str | None] = mapped_column(String(512))
    source_path: Mapped[str | None] = mapped_column(Text)
    mandal_id: Mapped[UUID | None] = mapped_column(ForeignKey("mandals.id"), index=True)
    gram_panchayat_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("gram_panchayats.id"), index=True
    )
    habitation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("habitations.id"), index=True
    )
    needs_field_verification: Mapped[bool] = mapped_column(Boolean, default=False)
    geom: Mapped[object | None] = mapped_column(
        Geometry("GEOMETRY", srid=4326, spatial_index=True)
    )
    properties: Mapped[dict] = mapped_column(JSONB, default=dict)
    __table_args__ = (
        UniqueConstraint("source_sha256", "source_key", name="uq_official_source_feature"),
    )


class Department(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "departments"
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    works: Mapped[list[Work]] = relationship(back_populates="department")


class Grant(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "grants"
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    fiscal_year: Mapped[str] = mapped_column(String(16))
    allocated_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    works: Mapped[list[Work]] = relationship(back_populates="grant")


class Contractor(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "contractors"
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    registration_number: Mapped[str | None] = mapped_column(String(128), unique=True)
    mobile_number: Mapped[str | None] = mapped_column(String(20))
    agreements: Mapped[list[Agreement]] = relationship(back_populates="contractor")


class Officer(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "officers"
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), unique=True)
    employee_code: Mapped[str] = mapped_column(String(64), unique=True)
    designation: Mapped[str] = mapped_column(String(128))
    department_id: Mapped[UUID | None] = mapped_column(ForeignKey("departments.id"), index=True)
    user: Mapped[User | None] = relationship(back_populates="officer")
    department: Mapped[Department | None] = relationship()
    works: Mapped[list[Work]] = relationship(back_populates="assigned_officer")


class Work(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "works"
    work_code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    mandal_id: Mapped[UUID] = mapped_column(ForeignKey("mandals.id"), index=True)
    gram_panchayat_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("gram_panchayats.id"), index=True
    )
    habitation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("habitations.id"), index=True
    )
    department_id: Mapped[UUID] = mapped_column(ForeignKey("departments.id"), index=True)
    grant_id: Mapped[UUID | None] = mapped_column(ForeignKey("grants.id"), index=True)
    assigned_officer_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("officers.id"), index=True
    )
    work_type: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), default="planned")
    sanction_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0)
    start_date: Mapped[date | None] = mapped_column(Date)
    expected_completion_date: Mapped[date | None] = mapped_column(Date)
    handover_status: Mapped[str] = mapped_column(String(32), default="not_handed_over")
    geom: Mapped[object | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=True)
    )
    mandal: Mapped[Mandal] = relationship(back_populates="works")
    gram_panchayat: Mapped[GramPanchayat | None] = relationship(back_populates="works")
    habitation: Mapped[Habitation | None] = relationship(back_populates="works")
    department: Mapped[Department] = relationship(back_populates="works")
    grant: Mapped[Grant | None] = relationship(back_populates="works")
    assigned_officer: Mapped[Officer | None] = relationship(back_populates="works")
    agreements: Mapped[list[Agreement]] = relationship(back_populates="work")
    sanctions: Mapped[list[Sanction]] = relationship(back_populates="work")
    progress_records: Mapped[list[WorkProgress]] = relationship(back_populates="work")
    bills: Mapped[list[Bill]] = relationship(back_populates="work")
    inspections: Mapped[list[Inspection]] = relationship(back_populates="work")
    responsible_officers: Mapped[list[WorkResponsibleOfficer]] = relationship(
        back_populates="work", cascade="all, delete-orphan"
    )
    extensions: Mapped[list[WorkExtension]] = relationship(
        back_populates="work", cascade="all, delete-orphan"
    )
    bottlenecks: Mapped[list[WorkBottleneck]] = relationship(
        back_populates="work", cascade="all, delete-orphan"
    )
    actions: Mapped[list[WorkAction]] = relationship(
        back_populates="work", cascade="all, delete-orphan"
    )
    field_locations: Mapped[list[FieldLocationUpdate]] = relationship(
        back_populates="work"
    )
    weekly_camera_captures: Mapped[list[WeeklyCameraCapture]] = relationship(
        back_populates="work"
    )
    water_jjm_assets: Mapped[list[WaterJJMAsset]] = relationship(
        back_populates="work"
    )


class Agreement(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "agreements"
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    contractor_id: Mapped[UUID] = mapped_column(ForeignKey("contractors.id"), index=True)
    agreement_number: Mapped[str] = mapped_column(String(128), unique=True)
    agreement_date: Mapped[date] = mapped_column(Date)
    agreement_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    work: Mapped[Work] = relationship(back_populates="agreements")
    contractor: Mapped[Contractor] = relationship(back_populates="agreements")


class Sanction(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "sanctions"
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    sanction_number: Mapped[str] = mapped_column(String(128), unique=True)
    sanction_date: Mapped[date] = mapped_column(Date)
    sanction_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    source_reference: Mapped[str | None] = mapped_column(String(255))
    work: Mapped[Work] = relationship(back_populates="sanctions")


class WorkProgress(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "work_progress"
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    progress_date: Mapped[date] = mapped_column(Date, index=True)
    physical_progress_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    physical_progress_description: Mapped[str | None] = mapped_column(Text)
    is_100_percent_complete: Mapped[bool] = mapped_column(Boolean, default=False)
    work: Mapped[Work] = relationship(back_populates="progress_records")
    __table_args__ = (
        CheckConstraint(
            "physical_progress_percent >= 0 AND physical_progress_percent <= 100",
            name="progress_percent_range",
        ),
        UniqueConstraint("work_id", "progress_date", name="uq_work_progress_date"),
    )


class Bill(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "bills"
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    bill_number: Mapped[str] = mapped_column(String(128), unique=True)
    bill_date: Mapped[date] = mapped_column(Date)
    bill_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    net_passed_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    certified_bill_status: Mapped[str] = mapped_column(String(32), default="uncertified")
    certified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32), default="submitted")
    work: Mapped[Work] = relationship(back_populates="bills")
    certified_payments: Mapped[list[CertifiedPayment]] = relationship(back_populates="bill")
    __table_args__ = (
        CheckConstraint(
            "net_passed_amount IS NULL OR net_passed_amount >= 0",
            name="bill_net_passed_amount",
        ),
    )


class CertifiedPayment(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "certified_payments"
    bill_id: Mapped[UUID] = mapped_column(ForeignKey("bills.id"), index=True)
    payment_reference: Mapped[str] = mapped_column(String(128), unique=True)
    certified_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    certified_date: Mapped[date] = mapped_column(Date)
    bill: Mapped[Bill] = relationship(back_populates="certified_payments")
    __table_args__ = (
        CheckConstraint("certified_amount >= 0", name="certified_payment_amount"),
    )


class UncertifiedClaim(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "uncertified_claims"
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    claim_reference: Mapped[str] = mapped_column(String(128), unique=True)
    claim_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    claim_date: Mapped[date] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="submitted")
    work: Mapped[Work] = relationship()
    __table_args__ = (
        CheckConstraint("claim_amount >= 0", name="uncertified_claim_amount"),
    )


class WorkResponsibleOfficer(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "work_responsible_officers"
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    officer_id: Mapped[UUID] = mapped_column(ForeignKey("officers.id"), index=True)
    responsibility_type: Mapped[str] = mapped_column(String(64), default="responsible")
    work: Mapped[Work] = relationship(back_populates="responsible_officers")
    officer: Mapped[Officer] = relationship()
    __table_args__ = (
        UniqueConstraint(
            "work_id",
            "officer_id",
            "responsibility_type",
            name="uq_work_responsible_officer",
        ),
    )


class WorkExtension(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "work_extensions"
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    extension_reference: Mapped[str] = mapped_column(String(128), unique=True)
    original_expected_completion_date: Mapped[date] = mapped_column(Date)
    revised_expected_completion_date: Mapped[date] = mapped_column(Date)
    reason: Mapped[str] = mapped_column(Text)
    approved_by: Mapped[str | None] = mapped_column(String(255))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    work: Mapped[Work] = relationship(back_populates="extensions")


class WorkBottleneck(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "work_bottlenecks"
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    bottleneck_type: Mapped[str] = mapped_column(String(64))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="open")
    identified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    work: Mapped[Work] = relationship(back_populates="bottlenecks")


class WorkAction(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "work_actions"
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    action_owner_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id"), index=True
    )
    action_owner_name: Mapped[str | None] = mapped_column(String(255))
    action_description: Mapped[str] = mapped_column(Text)
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    status: Mapped[str] = mapped_column(String(32), default="open")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    work: Mapped[Work] = relationship(back_populates="actions")
    action_owner: Mapped[User | None] = relationship()


class Inspection(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "inspections"
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    inspector_user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    inspection_uuid: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), unique=True)
    device_uuid: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), index=True)
    device_info: Mapped[dict | None] = mapped_column(JSONB)
    device_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    server_receipt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    payload_hash: Mapped[str] = mapped_column(String(64), index=True)
    source: Mapped[str] = mapped_column(String(16), default="direct")
    sync_status: Mapped[str] = mapped_column(String(32), default="synced")
    sync_error: Mapped[str | None] = mapped_column(Text)
    conflict_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    review_status: Mapped[str] = mapped_column(String(32), default="pending_review", index=True)
    correction_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resubmission_of_inspection_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("inspections.id"), index=True
    )
    resubmission_count: Mapped[int] = mapped_column(Integer, default=0)
    inspection_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    remarks: Mapped[str | None] = mapped_column(Text)
    visible_progress: Mapped[bool | None] = mapped_column(Boolean)
    no_visible_progress_reason: Mapped[str | None] = mapped_column(Text)
    gps_accuracy_meters: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    geom: Mapped[object | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=True)
    )
    work: Mapped[Work] = relationship(back_populates="inspections")
    inspector: Mapped[User] = relationship()
    images: Mapped[list[InspectionImage]] = relationship(back_populates="inspection")
    ai_comparisons: Mapped[list[AIComparison]] = relationship(back_populates="inspection")
    review_decisions: Mapped[list[ReviewDecision]] = relationship(
        back_populates="inspection",
        foreign_keys="ReviewDecision.inspection_id",
    )
    resubmission_of: Mapped[Inspection | None] = relationship(
        remote_side="Inspection.id",
        foreign_keys=[resubmission_of_inspection_id],
    )


class InspectionImage(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "inspection_images"
    inspection_id: Mapped[UUID] = mapped_column(ForeignKey("inspections.id"), index=True)
    image_role: Mapped[str] = mapped_column(String(32))
    storage_uri: Mapped[str] = mapped_column(Text)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    device_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    checksum: Mapped[str | None] = mapped_column(String(128))
    original_filename: Mapped[str | None] = mapped_column(String(255))
    image_mime_type: Mapped[str | None] = mapped_column(String(64))
    image_size_bytes: Mapped[int | None] = mapped_column(Integer)
    image_width: Mapped[int | None] = mapped_column(Integer)
    image_height: Mapped[int | None] = mapped_column(Integer)
    perceptual_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    quality_information: Mapped[dict | None] = mapped_column(JSONB)
    is_baseline: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    baseline_key: Mapped[str | None] = mapped_column(String(128), index=True)
    geom: Mapped[object | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=True)
    )
    inspection: Mapped[Inspection] = relationship(back_populates="images")
    __table_args__ = (
        UniqueConstraint("inspection_id", "image_role", name="uq_inspection_image_role"),
    )


class AIComparison(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "ai_comparisons"
    inspection_id: Mapped[UUID] = mapped_column(ForeignKey("inspections.id"), index=True)
    previous_image_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("inspection_images.id")
    )
    current_image_id: Mapped[UUID] = mapped_column(ForeignKey("inspection_images.id"))
    result_category: Mapped[str] = mapped_column(String(32))
    explanation: Mapped[str | None] = mapped_column(Text)
    model_version: Mapped[str | None] = mapped_column(String(64))
    quality_information: Mapped[dict | None] = mapped_column(JSONB)
    provider: Mapped[str] = mapped_column(String(32), default="local_cv")
    comparison_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    previous_sha256: Mapped[str | None] = mapped_column(String(64))
    current_sha256: Mapped[str | None] = mapped_column(String(64))
    viewpoint_match: Mapped[bool | None] = mapped_column(Boolean)
    viewpoint_distance_meters: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    perceptual_hash_distance: Mapped[int | None] = mapped_column(Integer)
    inspection_gap_days: Mapped[int | None] = mapped_column(Integer)
    inspection: Mapped[Inspection] = relationship(back_populates="ai_comparisons")
    previous_image: Mapped[InspectionImage | None] = relationship(
        foreign_keys=[previous_image_id]
    )
    current_image: Mapped[InspectionImage] = relationship(foreign_keys=[current_image_id])
    review_decisions: Mapped[list[ReviewDecision]] = relationship(back_populates="comparison")
    __table_args__ = (
        CheckConstraint(
            "result_category IN ('visible_progress', 'no_visible_change', "
            "'possible_damage', 'cannot_compare')",
            name="ai_result_category",
        ),
    )


class ReviewDecision(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "review_decisions"
    inspection_id: Mapped[UUID] = mapped_column(
        ForeignKey("inspections.id"), index=True
    )
    comparison_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("ai_comparisons.id"), index=True
    )
    reviewer_user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    decision: Mapped[str] = mapped_column(String(32))
    comments: Mapped[str | None] = mapped_column(Text)
    return_reason: Mapped[str | None] = mapped_column(Text)
    correction_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewer_comments: Mapped[str | None] = mapped_column(Text)
    review_status: Mapped[str] = mapped_column(String(32), default="pending_review")
    inspection: Mapped[Inspection] = relationship(
        back_populates="review_decisions",
        foreign_keys=[inspection_id],
    )
    comparison: Mapped[AIComparison | None] = relationship(back_populates="review_decisions")
    reviewer: Mapped[User] = relationship()


class Notification(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "notifications"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    notification_type: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(255))
    message: Mapped[str] = mapped_column(Text)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    payload: Mapped[dict | None] = mapped_column(JSONB)
    user: Mapped[User] = relationship(back_populates="notifications")


class UserSetting(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "user_settings"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    key: Mapped[str] = mapped_column(String(128))
    value: Mapped[dict] = mapped_column(JSONB)
    user: Mapped[User] = relationship(back_populates="settings")
    __table_args__ = (
        UniqueConstraint("user_id", "key", name="uq_user_setting_key"),
    )


class FieldLocationUpdate(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "field_location_updates"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    device_uuid: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), index=True)
    device_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    server_receipt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    gps_accuracy_meters: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    geom: Mapped[object] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=True)
    )
    source: Mapped[str] = mapped_column(String(16), default="live")
    user: Mapped[User] = relationship(back_populates="field_locations")
    work: Mapped[Work] = relationship(back_populates="field_locations")


class WeeklyCameraCapture(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "weekly_camera_captures"
    work_id: Mapped[UUID] = mapped_column(ForeignKey("works.id"), index=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    week_start: Mapped[date] = mapped_column(Date, index=True)
    device_uuid: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), index=True)
    device_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    server_receipt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    capture_source: Mapped[str] = mapped_column(String(16), default="live_camera")
    storage_uri: Mapped[str] = mapped_column(Text)
    checksum: Mapped[str] = mapped_column(String(64), index=True)
    image_mime_type: Mapped[str] = mapped_column(String(64))
    image_size_bytes: Mapped[int] = mapped_column(Integer)
    image_width: Mapped[int] = mapped_column(Integer)
    image_height: Mapped[int] = mapped_column(Integer)
    geom: Mapped[object | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=True)
    )
    work: Mapped[Work] = relationship(back_populates="weekly_camera_captures")
    user: Mapped[User] = relationship(back_populates="weekly_camera_captures")
    __table_args__ = (
        UniqueConstraint("work_id", "week_start", name="uq_weekly_camera_work_week"),
    )


class WaterJJMAsset(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "water_jjm_assets"
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    asset_type: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), default="active")
    mandal_id: Mapped[UUID | None] = mapped_column(ForeignKey("mandals.id"), index=True)
    gram_panchayat_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("gram_panchayats.id"), index=True
    )
    habitation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("habitations.id"), index=True
    )
    work_id: Mapped[UUID | None] = mapped_column(ForeignKey("works.id"), index=True)
    properties: Mapped[dict | None] = mapped_column(JSONB)
    geom: Mapped[object | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=True)
    )
    mandal: Mapped[Mandal | None] = relationship()
    gram_panchayat: Mapped[GramPanchayat | None] = relationship()
    habitation: Mapped[Habitation | None] = relationship()
    work: Mapped[Work | None] = relationship(back_populates="water_jjm_assets")


class AuditLog(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "audit_logs"
    actor_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(64))
    entity_type: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    old_values: Mapped[dict | None] = mapped_column(JSONB)
    new_values: Mapped[dict | None] = mapped_column(JSONB)
    ip_address: Mapped[str | None] = mapped_column(String(45))
    actor: Mapped[User | None] = relationship(back_populates="audit_logs")


class DeviceRegistration(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "device_registrations"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    device_uuid: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), unique=True)
    platform: Mapped[str] = mapped_column(String(32))
    device_name: Mapped[str | None] = mapped_column(String(128))
    push_token: Mapped[str | None] = mapped_column(Text)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    device_info: Mapped[dict | None] = mapped_column(JSONB)
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    user: Mapped[User] = relationship(back_populates="device_registrations")


class SyncRecord(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "sync_records"
    request_uuid: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), unique=True)
    inspection_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("inspections.id"), index=True
    )
    payload_hash: Mapped[str] = mapped_column(String(64), index=True)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    entity_type: Mapped[str] = mapped_column(String(64))
    operation: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(32), default="pending")
    payload: Mapped[dict] = mapped_column(JSONB)
    error_message: Mapped[str | None] = mapped_column(Text)
    synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    server_receipt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    conflict_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    user: Mapped[User | None] = relationship()
    inspection: Mapped[Inspection | None] = relationship()
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'processing', 'synced', 'failed')",
            name="sync_status",
        ),
    )


class RefreshToken(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "refresh_tokens"
    jti: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), unique=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    replaced_by_jti: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    user: Mapped[User] = relationship(back_populates="refresh_tokens")


class PasswordResetToken(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "password_reset_tokens"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    user: Mapped[User] = relationship(back_populates="password_reset_tokens")


Index("ix_mandal_name", Mandal.name)
Index("ix_gp_name", GramPanchayat.name)
Index("ix_habitation_name", Habitation.name)
Index("ix_work_status", Work.status)
Index("ix_inspection_date", Inspection.inspection_date)
Index("ix_notification_unread", Notification.user_id, Notification.read_at)
