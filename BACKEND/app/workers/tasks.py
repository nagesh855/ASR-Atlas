from uuid import UUID

from app.workers.celery_app import celery_app

if celery_app is None:
    def _not_available(*args, **kwargs):
        raise RuntimeError("Celery is not installed")
    gis_process = image_process = ai_compare = notification = report_generate = retry_failed = _not_available
else:
    @celery_app.task(bind=True, autoretry_for=(RuntimeError,), retry_backoff=True, max_retries=5)
    def gis_process(self, source_uri: str, filename: str, target_entity: str, actor_user_id: str):
        from app.db.session import get_sessionmaker
        from app.services.gis_import import import_file
        db = get_sessionmaker()()
        try:
            from app.services.storage import get_storage
            content = get_storage().get(source_uri)
            record = import_file(
                db,
                content=content,
                filename=filename,
                target_entity=target_entity,
                actor_user_id=UUID(actor_user_id),
            )
            return {"import_id": str(record.id), "status": record.status}
        finally:
            db.close()

    @celery_app.task(bind=True, autoretry_for=(RuntimeError,), retry_backoff=True, max_retries=5)
    def image_process(self, inspection_image_id: str):
        from app.db.session import get_sessionmaker
        from app.db.models import InspectionImage
        db = get_sessionmaker()()
        try:
            image = db.get(InspectionImage, UUID(inspection_image_id))
            if image is None:
                raise RuntimeError("Image not found")
            from app.security.image_analysis import image_quality, perceptual_hash
            from app.services.storage import get_storage
            content = get_storage().get(image.storage_uri)
            quality = image_quality(content)
            perceptual_hash_value = perceptual_hash(content)
            image.perceptual_hash = perceptual_hash_value
            image.quality_information = quality
            db.commit()
            return {
                "image_id": inspection_image_id,
                "checksum": image.checksum,
                "quality_score": quality["quality_score"],
                "perceptual_hash": perceptual_hash_value,
            }
        finally:
            db.close()

    @celery_app.task(bind=True, autoretry_for=(RuntimeError,), retry_backoff=True, max_retries=5)
    def ai_compare(self, inspection_id: str, user_id: str):
        from app.db.session import get_sessionmaker
        from app.db.models import User
        from app.security.authorization import AuthenticatedUser
        from app.services.ai_comparison import AIComparisonService
        db = get_sessionmaker()()
        try:
            user = db.get(User, UUID(user_id))
            if user is None:
                raise RuntimeError("User not found")
            current = AuthenticatedUser(
                user=user,
                role_code=user.role.code,
                permissions={permission.code for permission in user.role.permissions},
            )
            comparison = AIComparisonService(db).compare(UUID(inspection_id), current.user)
            return {"comparison_id": str(comparison.id), "category": comparison.result_category}
        finally:
            db.close()

    @celery_app.task(bind=True, autoretry_for=(RuntimeError,), retry_backoff=True, max_retries=5)
    def notification(self, user_id: str, notification_type: str, title: str, message: str):
        from app.db.session import get_sessionmaker
        from app.db.models import Notification
        db = get_sessionmaker()()
        try:
            db.add(Notification(
                user_id=UUID(user_id),
                notification_type=notification_type,
                title=title,
                message=message,
            ))
            db.commit()
            from app.services.event_bus import publish_event
            publish_event({
                "type": "notification",
                "user_id": user_id,
                "notification_type": notification_type,
                "title": title,
            })
            return {"status": "created"}
        finally:
            db.close()

    @celery_app.task(bind=True, autoretry_for=(RuntimeError,), retry_backoff=True, max_retries=5)
    def report_generate(self, report_type: str, entity_id: str, output_dir: str = "./reports"):
        from pathlib import Path
        from app.db.session import get_sessionmaker
        from app.db.models import Work
        db = get_sessionmaker()()
        try:
            from app.db.models import Inspection
            from sqlalchemy import select
            from app.services.finance import FinanceService
            from app.security.authorization import AuthenticatedUser
            from app.db.models import User
            if report_type == "work":
                work = db.get(Work, UUID(entity_id))
                if work is None:
                    raise RuntimeError("Work not found")
                payload = {"work_id": entity_id, "work_code": work.work_code, "status": work.status}
            elif report_type == "financial":
                work = db.get(Work, UUID(entity_id))
                if work is None:
                    raise RuntimeError("Work not found")
                from app.db.models import Role
                user = db.scalars(
                    select(User)
                    .join(Role, User.role_id == Role.id)
                    .where(Role.code == "super_admin")
                ).first()
                if user is None:
                    raise RuntimeError("Super admin unavailable")
                current = AuthenticatedUser(
                    user=user,
                    role_code="super_admin",
                    permissions=set(),
                )
                payload = FinanceService(db).summary(UUID(entity_id), current.user)
            elif report_type == "inspection":
                inspection = db.get(Inspection, UUID(entity_id))
                if inspection is None:
                    raise RuntimeError("Inspection not found")
                payload = {
                    "inspection_id": entity_id,
                    "inspection_uuid": str(inspection.inspection_uuid),
                    "review_status": inspection.review_status,
                }
            else:
                raise RuntimeError("Unsupported report type")
            Path(output_dir).mkdir(parents=True, exist_ok=True)
            path = Path(output_dir) / f"{report_type}-{entity_id}.json"
            import json
            path.write_text(json.dumps(payload, default=str), encoding="utf-8")
            return {"path": str(path)}
        finally:
            db.close()

    @celery_app.task(bind=True, autoretry_for=(RuntimeError,), retry_backoff=True, max_retries=5)
    def retry_failed(self, task_name: str, payload: dict):
        result = celery_app.send_task(
            task_name,
            args=payload.get("args", []),
            kwargs=payload.get("kwargs", {}),
        )
        return {"task_name": task_name, "async_result_id": result.id, "status": "retried"}
