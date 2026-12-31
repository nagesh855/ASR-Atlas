from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import (
    DeviceRegistration,
    Inspection,
    InspectionImage,
    SyncRecord,
    Work,
)
from app.schemas.inspections import (
    DeviceRegisterRequest,
    InspectionSubmit,
    InspectionSyncRequest,
)
from app.security.inspection_validation import (
    decode_base64_image,
    decode_and_validate_image,
    payload_hash,
    validate_gps,
)
from app.security.work_scope import work_in_scope
from app.services.storage import get_storage
from app.services.event_bus import publish_event


class InspectionService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _validate_user_and_work(
        self,
        current_user,
        data: InspectionSubmit,
    ) -> Work:
        if data.user_id != current_user.user.id:
            raise HTTPException(status_code=403, detail="User ID does not match authenticated user")
        work = self.db.get(Work, data.work_id)
        if work is None or work.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Work not found")
        if not work_in_scope(self.db, current_user, work):
            raise HTTPException(status_code=403, detail="Work outside your jurisdiction")
        return work

    def _validate_device(self, current_user, device_uuid: UUID) -> DeviceRegistration:
        device = self.db.scalars(
            select(DeviceRegistration).where(
                DeviceRegistration.device_uuid == device_uuid,
                DeviceRegistration.deleted_at.is_(None),
            )
        ).first()
        if device is None or device.user_id != current_user.user.id:
            raise HTTPException(status_code=403, detail="Device is not registered to this user")
        return device

    def _hash_submit(self, data: InspectionSubmit, checksum: str) -> str:
        values = data.model_dump(mode="json")
        values["image_checksum"] = checksum
        return payload_hash(values)

    def _existing_uuid(self, inspection_uuid: UUID) -> Inspection | None:
        return self.db.scalars(
            select(Inspection).where(Inspection.inspection_uuid == inspection_uuid)
        ).first()

    def _save_image(self, content: bytes, checksum: str, suffix: str) -> str:
        return get_storage().put(content, suffix=suffix)

    def _create_inspection(
        self,
        *,
        current_user,
        data: InspectionSubmit,
        content: bytes,
        checksum: str,
        size: int,
        width: int,
        height: int,
        image_format: str,
        filename: str,
        mime_type: str,
        source: str,
        payload_hash_override: str | None = None,
        create_sync_record: bool = True,
    ) -> Inspection:
        validate_gps(data.latitude, data.longitude, data.gps_accuracy_meters)
        work = self._validate_user_and_work(current_user, data)
        self._validate_device(current_user, data.device_uuid)
        hash_value = payload_hash_override or self._hash_submit(data, checksum)
        existing = self._existing_uuid(data.inspection_uuid)
        if existing is not None:
            if existing.payload_hash == hash_value:
                return existing
            raise HTTPException(status_code=409, detail="Inspection UUID conflict")
        storage_uri = self._save_image(content, checksum, image_format)
        now = datetime.now(UTC)
        inspection = Inspection(
            work_id=work.id,
            inspector_user_id=current_user.user.id,
            inspection_uuid=data.inspection_uuid,
            device_uuid=data.device_uuid,
            device_info=data.device_info.model_dump(),
            device_timestamp=data.device_timestamp,
            server_receipt_at=now,
            inspection_date=data.device_timestamp,
            payload_hash=hash_value,
            source=source,
            sync_status="synced",
            resubmission_of_inspection_id=data.resubmission_of_inspection_id,
            remarks=data.remarks,
            visible_progress=data.visible_progress,
            no_visible_progress_reason=data.no_visible_progress_reason,
            gps_accuracy_meters=(
                Decimal(str(data.gps_accuracy_meters))
                if data.gps_accuracy_meters is not None
                else None
            ),
            geom=f"SRID=4326;POINT({data.longitude} {data.latitude})",
        )
        self.db.add(inspection)
        self.db.flush()
        if data.resubmission_of_inspection_id is not None:
            original = self.db.get(
                Inspection,
                data.resubmission_of_inspection_id,
            )
            if original is None or original.review_status != "returned":
                raise HTTPException(
                    status_code=422,
                    detail="Resubmission parent must be a returned inspection",
                )
            original.resubmission_count += 1
        image = InspectionImage(
            inspection_id=inspection.id,
            image_role="current",
            storage_uri=storage_uri,
            original_filename=filename,
            image_mime_type=mime_type,
            image_size_bytes=size,
            image_width=width,
            image_height=height,
            checksum=checksum,
            captured_at=data.device_timestamp,
            device_timestamp=data.device_timestamp,
            geom=f"SRID=4326;POINT({data.longitude} {data.latitude})",
        )
        self.db.add(image)
        if create_sync_record:
            sync = SyncRecord(
                request_uuid=data.inspection_uuid,
                inspection_id=inspection.id,
                payload_hash=hash_value,
                user_id=current_user.user.id,
                entity_type="inspection",
                operation="create",
                status="synced",
                payload=data.model_dump(mode="json"),
                synced_at=now,
                server_receipt_at=now,
                attempt_count=1,
                last_attempt_at=now,
            )
            self.db.add(sync)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Inspection UUID conflict") from exc
        self.db.refresh(inspection)
        publish_event({
            "type": "inspection_status",
            "inspection_id": str(inspection.id),
            "work_id": str(inspection.work_id),
            "mandal_id": str(inspection.work.mandal_id),
            "sync_status": inspection.sync_status,
            "user_id": str(inspection.inspector_user_id),
        })
        return inspection

    def submit_direct(
        self,
        *,
        current_user,
        data: InspectionSubmit,
        content: bytes,
        filename: str,
        mime_type: str,
    ) -> Inspection:
        checksum, size, width, height, image_format = decode_and_validate_image(
            content,
            mime_type=mime_type,
            filename=filename,
            expected_checksum=data.image_checksum,
        )
        return self._create_inspection(
            current_user=current_user,
            data=data,
            content=content,
            checksum=checksum,
            size=size,
            width=width,
            height=height,
            image_format=image_format,
            filename=filename,
            mime_type=mime_type,
            source="direct",
        )

    def sync(self, current_user, data: InspectionSyncRequest) -> dict:
        submit = InspectionSubmit(**data.model_dump(exclude={"image_base64", "image_mime_type", "image_filename"}))
        hash_value = payload_hash(data.model_dump(mode="json"))
        existing_sync = self.db.scalars(
            select(SyncRecord).where(SyncRecord.request_uuid == data.inspection_uuid)
        ).first()
        if existing_sync is not None and existing_sync.payload_hash != hash_value:
            existing_sync.conflict_detected = True
            self.db.commit()
            publish_event({
                "type": "sync_status",
                "request_uuid": str(data.inspection_uuid),
                "inspection_id": str(existing_sync.inspection_id) if existing_sync.inspection_id else None,
                "status": "conflict",
                "user_id": str(current_user.user.id),
            })
            return {
                "inspection_uuid": data.inspection_uuid,
                "status": "conflict",
                "inspection_id": existing_sync.inspection_id,
                "sync_record_id": existing_sync.id,
                "server_receipt_at": existing_sync.server_receipt_at,
                "message": "Inspection UUID already used with different payload",
                "conflict": True,
            }
        existing = self._existing_uuid(data.inspection_uuid)
        if existing is not None:
            if existing.payload_hash == hash_value:
                publish_event({
                    "type": "sync_status",
                    "request_uuid": str(data.inspection_uuid),
                    "inspection_id": str(existing.id),
                    "status": "duplicate",
                    "user_id": str(current_user.user.id),
                })
                return {
                    "inspection_uuid": data.inspection_uuid,
                    "status": "duplicate",
                    "inspection_id": existing.id,
                    "sync_record_id": existing_sync.id if existing_sync else None,
                    "server_receipt_at": existing.server_receipt_at,
                    "message": "Inspection already synchronized",
                    "conflict": False,
                }
            publish_event({
                "type": "sync_status",
                "request_uuid": str(data.inspection_uuid),
                "inspection_id": str(existing.id),
                "status": "conflict",
                "user_id": str(current_user.user.id),
            })
            return {
                "inspection_uuid": data.inspection_uuid,
                "status": "conflict",
                "inspection_id": existing.id,
                "sync_record_id": existing_sync.id if existing_sync else None,
                "server_receipt_at": existing.server_receipt_at,
                "message": "Inspection UUID conflict",
                "conflict": True,
            }
        now = datetime.now(UTC)
        if existing_sync is None:
            existing_sync = SyncRecord(
                request_uuid=data.inspection_uuid,
                payload_hash=hash_value,
                user_id=current_user.user.id,
                entity_type="inspection",
                operation="create",
                status="pending",
                payload=data.model_dump(mode="json"),
                attempt_count=0,
            )
            self.db.add(existing_sync)
            self.db.flush()
        existing_sync.status = "processing"
        existing_sync.attempt_count += 1
        existing_sync.last_attempt_at = now
        existing_sync.last_error = None
        self.db.commit()
        try:
            content, checksum, size, width, height, image_format = decode_base64_image(
                data.image_base64,
                mime_type=data.image_mime_type,
                filename=data.image_filename,
                expected_checksum=data.image_checksum,
            )
            inspection = self._create_inspection(
                current_user=current_user,
                data=submit,
                content=content,
                checksum=checksum,
                size=size,
                width=width,
                height=height,
                image_format=image_format,
                filename=data.image_filename,
                mime_type=data.image_mime_type,
                source="offline",
                payload_hash_override=hash_value,
                create_sync_record=False,
            )
            existing_sync.inspection_id = inspection.id
            existing_sync.status = "synced"
            existing_sync.synced_at = datetime.now(UTC)
            existing_sync.server_receipt_at = inspection.server_receipt_at
            self.db.commit()
            publish_event({
                "type": "sync_status",
                "request_uuid": str(data.inspection_uuid),
                "inspection_id": str(inspection.id),
                "status": "synced",
                "user_id": str(current_user.user.id),
            })
            return {
                "inspection_uuid": data.inspection_uuid,
                "status": "synced",
                "inspection_id": inspection.id,
                "sync_record_id": existing_sync.id,
                "server_receipt_at": inspection.server_receipt_at,
                "message": "Inspection synchronized",
                "conflict": False,
            }
        except HTTPException as exc:
            existing_sync.status = "failed"
            existing_sync.last_error = str(exc.detail)
            existing_sync.last_attempt_at = datetime.now(UTC)
            if exc.status_code == 409:
                existing_sync.conflict_detected = True
            self.db.commit()
            publish_event({
                "type": "sync_status",
                "request_uuid": str(data.inspection_uuid),
                "status": "failed",
                "user_id": str(current_user.user.id),
            })
            raise
        except (ValueError, OSError, SQLAlchemyError) as exc:
            existing_sync.status = "failed"
            existing_sync.last_error = str(exc)
            existing_sync.last_attempt_at = datetime.now(UTC)
            self.db.commit()
            publish_event({
                "type": "sync_status",
                "request_uuid": str(data.inspection_uuid),
                "status": "failed",
                "user_id": str(current_user.user.id),
            })
            return {
                "inspection_uuid": data.inspection_uuid,
                "status": "failed",
                "inspection_id": None,
                "sync_record_id": existing_sync.id,
                "server_receipt_at": None,
                "message": str(exc),
                "conflict": False,
            }
