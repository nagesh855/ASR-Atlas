from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import (
    Department,
    GramPanchayat,
    Grant,
    Habitation,
    Mandal,
    Officer,
    Work,
    WorkAction,
    WorkBottleneck,
    WorkExtension,
    WorkProgress,
    WorkResponsibleOfficer,
)
from app.schemas.works import (
    WorkActionCreate,
    WorkBottleneckCreate,
    WorkCreate,
    WorkExtensionCreate,
    WorkProgressCreate,
    WorkUpdate,
)
from app.security.work_scope import work_in_scope
from app.security.gis_scope import allowed_scope_ids
from app.services.event_bus import publish_event


class WorkService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _validate_fk(self, model, value: UUID | None, label: str) -> None:
        if value is not None and self.db.get(model, value) is None:
            raise HTTPException(status_code=422, detail=f"Invalid {label}")

    def _validate_hierarchy(self, data, current_user) -> None:
        mandal = self.db.get(Mandal, data.mandal_id)
        if mandal is None or mandal.deleted_at is not None:
            raise HTTPException(status_code=422, detail="Invalid mandal")
        if data.gram_panchayat_id is not None:
            gp = self.db.get(GramPanchayat, data.gram_panchayat_id)
            if gp is None or gp.deleted_at is not None or gp.mandal_id != data.mandal_id:
                raise HTTPException(status_code=422, detail="Invalid Gram Panchayat")
        if data.habitation_id is not None:
            habitation = self.db.get(Habitation, data.habitation_id)
            if (
                habitation is None
                or habitation.deleted_at is not None
                or data.gram_panchayat_id is None
                or habitation.gram_panchayat_id != data.gram_panchayat_id
            ):
                raise HTTPException(status_code=422, detail="Invalid habitation")
        self._validate_fk(Department, data.department_id, "department")
        self._validate_fk(Grant, data.grant_id, "grant")
        self._validate_fk(Officer, data.assigned_officer_id, "assigned officer")
        if current_user.role.code == "super_admin":
            return
        if current_user.role.code == "field_engineer":
            raise HTTPException(status_code=403, detail="Field engineer cannot create works")
        scope = allowed_scope_ids(self.db, current_user)
        allowed = (
            data.mandal_id in scope["mandal"]
            or (
                data.gram_panchayat_id is not None
                and data.gram_panchayat_id in scope["gram_panchayat"]
            )
            or (
                data.habitation_id is not None
                and data.habitation_id in scope["habitation"]
            )
        )
        if not allowed:
            raise HTTPException(status_code=403, detail="Work outside your jurisdiction")

    def create(self, data: WorkCreate, current_user) -> Work:
        self._validate_hierarchy(data, current_user)
        if self.db.scalars(
            select(Work.id).where(Work.work_code == data.work_code).limit(1)
        ).first():
            raise HTTPException(status_code=409, detail="Work code exists")
        work = Work(**data.model_dump(exclude={"responsible_officers"}))
        self.db.add(work)
        self.db.flush()
        for item in data.responsible_officers:
            if self.db.get(Officer, item.officer_id) is None:
                raise HTTPException(status_code=422, detail="Invalid responsible officer")
            self.db.add(
                WorkResponsibleOfficer(
                    work_id=work.id,
                    officer_id=item.officer_id,
                    responsibility_type=item.responsibility_type,
                )
            )
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Work uniqueness conflict") from exc
        self.db.refresh(work)
        return work

    def list_works(
        self,
        current_user,
        *,
        skip: int,
        limit: int,
        mandal_id: UUID | None,
        gram_panchayat_id: UUID | None,
        habitation_id: UUID | None,
        department_id: UUID | None,
        grant_id: UUID | None,
        work_type: str | None,
        status: str | None,
        year: int | None,
    ) -> tuple[list[Work], int]:
        statement = select(Work).where(Work.deleted_at.is_(None))
        if mandal_id:
            statement = statement.where(Work.mandal_id == mandal_id)
        if gram_panchayat_id:
            statement = statement.where(Work.gram_panchayat_id == gram_panchayat_id)
        if habitation_id:
            statement = statement.where(Work.habitation_id == habitation_id)
        if department_id:
            statement = statement.where(Work.department_id == department_id)
        if grant_id:
            statement = statement.where(Work.grant_id == grant_id)
        if work_type:
            statement = statement.where(Work.work_type == work_type)
        if status:
            statement = statement.where(Work.status == status)
        if year:
            statement = statement.where(
                Work.start_date >= f"{year}-01-01",
                Work.start_date <= f"{year}-12-31",
            )
        works = list(self.db.scalars(statement.order_by(Work.work_code)))
        works = [work for work in works if work_in_scope(self.db, current_user, work)]
        total = len(works)
        return works[skip : skip + limit], total

    def get(self, work_id: UUID, current_user) -> Work:
        work = self.db.get(Work, work_id)
        if work is None or work.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Work not found")
        if not work_in_scope(self.db, current_user, work):
            raise HTTPException(status_code=403, detail="Work outside your jurisdiction")
        return work

    def update(self, work_id: UUID, current_user, data: WorkUpdate) -> Work:
        work = self.get(work_id, current_user)
        values = data.model_dump(exclude_unset=True)
        responsible = values.pop("responsible_officers", None)
        if "mandal_id" in values or "gram_panchayat_id" in values or "habitation_id" in values:
            merged = WorkCreate(
                work_code=work.work_code,
                name=work.name,
                mandal_id=values.get("mandal_id", work.mandal_id),
                gram_panchayat_id=values.get("gram_panchayat_id", work.gram_panchayat_id),
                habitation_id=values.get("habitation_id", work.habitation_id),
                department_id=values.get("department_id", work.department_id),
                grant_id=values.get("grant_id", work.grant_id),
                assigned_officer_id=values.get(
                    "assigned_officer_id", work.assigned_officer_id
                ),
                work_type=values.get("work_type", work.work_type),
                status=values.get("status", work.status),
                sanction_amount=values.get("sanction_amount", work.sanction_amount),
                start_date=values.get("start_date", work.start_date),
                expected_completion_date=values.get(
                    "expected_completion_date", work.expected_completion_date
                ),
                handover_status=values.get("handover_status", work.handover_status),
            )
            self._validate_hierarchy(merged, current_user)
        for key, value in values.items():
            setattr(work, key, value)
        if responsible is not None:
            now = datetime.now(UTC)
            for item in work.responsible_officers:
                item.deleted_at = now
            for item in responsible:
                self.db.add(
                    WorkResponsibleOfficer(
                        work_id=work.id,
                        officer_id=item.officer_id,
                        responsibility_type=item.responsibility_type,
                    )
                )
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Work uniqueness conflict") from exc
        self.db.refresh(work)
        return work

    def delete(self, work_id: UUID, current_user) -> None:
        work = self.get(work_id, current_user)
        work.deleted_at = datetime.now(UTC)
        self.db.commit()

    def progress(self, work_id: UUID, current_user, data: WorkProgressCreate) -> WorkProgress:
        work = self.get(work_id, current_user)
        progress = WorkProgress(work_id=work.id, **data.model_dump())
        self.db.add(progress)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Progress already exists for date") from exc
        self.db.refresh(progress)
        publish_event({
            "type": "work_progress",
            "work_id": str(work.id),
            "mandal_id": str(work.mandal_id),
            "gram_panchayat_id": str(work.gram_panchayat_id) if work.gram_panchayat_id else None,
            "habitation_id": str(work.habitation_id) if work.habitation_id else None,
            "progress_date": str(progress.progress_date),
            "physical_progress_percent": str(progress.physical_progress_percent),
            "assigned_officer_id": str(work.assigned_officer_id) if work.assigned_officer_id else None,
            "responsible_officer_ids": [
                str(row.officer_id)
                for row in self.db.scalars(
                    select(WorkResponsibleOfficer).where(
                        WorkResponsibleOfficer.work_id == work.id,
                        WorkResponsibleOfficer.deleted_at.is_(None),
                    )
                )
            ],
        })
        return progress

    def extension(self, work_id: UUID, current_user, data: WorkExtensionCreate) -> WorkExtension:
        work = self.get(work_id, current_user)
        extension = WorkExtension(work_id=work.id, **data.model_dump())
        self.db.add(extension)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Extension reference exists") from exc
        self.db.refresh(extension)
        return extension

    def bottleneck(
        self, work_id: UUID, current_user, data: WorkBottleneckCreate
    ) -> WorkBottleneck:
        work = self.get(work_id, current_user)
        item = WorkBottleneck(work_id=work.id, **data.model_dump())
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def action(self, work_id: UUID, current_user, data: WorkActionCreate) -> WorkAction:
        work = self.get(work_id, current_user)
        item = WorkAction(work_id=work.id, **data.model_dump())
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item
