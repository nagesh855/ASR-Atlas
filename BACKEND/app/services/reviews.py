from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    AIComparison,
    Inspection,
    Notification,
    ReviewDecision,
)
from app.schemas.reviews import AcceptRequest, ReturnRequest
from app.security.audit import record_audit
from app.security.work_scope import work_in_scope
from app.services.event_bus import publish_event


class ReviewService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _reviewer(self, current_user) -> None:
        if current_user.role_code not in {
            "assistant_engineer",
            "assistant_executive_engineer",
            "super_admin",
        }:
            raise HTTPException(status_code=403, detail="Reviewer role required")

    def _inspection(self, inspection_id: UUID, current_user) -> Inspection:
        inspection = self.db.get(Inspection, inspection_id)
        if inspection is None or inspection.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Inspection not found")
        user = current_user.user if hasattr(current_user, "user") else current_user
        if not work_in_scope(self.db, user, inspection.work):
            raise HTTPException(status_code=403, detail="Inspection outside jurisdiction")
        return inspection

    def _notify(
        self,
        *,
        user_id: UUID,
        notification_type: str,
        title: str,
        message: str,
        payload: dict,
    ) -> None:
        self.db.add(
            Notification(
                user_id=user_id,
                notification_type=notification_type,
                title=title,
                message=message,
                payload=payload,
            )
        )

    def accept(
        self,
        inspection_id: UUID,
        current_user,
        data: AcceptRequest,
        ip_address: str | None,
    ) -> ReviewDecision:
        self._reviewer(current_user)
        inspection = self._inspection(inspection_id, current_user)
        if inspection.review_status != "pending_review":
            raise HTTPException(status_code=409, detail="Inspection is not pending review")
        now = datetime.now(UTC)
        decision = ReviewDecision(
            inspection_id=inspection.id,
            comparison_id=None,
            reviewer_user_id=current_user.user.id,
            decision="accepted",
            comments=data.reviewer_comments,
            reviewer_comments=data.reviewer_comments,
            review_status="accepted",
        )
        inspection.review_status = "accepted"
        inspection.accepted_at = now
        self.db.add(decision)
        self._notify(
            user_id=inspection.inspector_user_id,
            notification_type="inspection_accepted",
            title="Inspection accepted",
            message="Your inspection was accepted by a reviewer.",
            payload={"inspection_id": str(inspection.id)},
        )
        record_audit(
            self.db,
            action="inspection_accepted",
            entity_type="inspection",
            entity_id=inspection.id,
            actor_user_id=current_user.user.id,
            ip_address=ip_address,
            new_values={"review_status": "accepted"},
        )
        self.db.commit()
        self.db.refresh(decision)
        publish_event({
            "type": "review_decision",
            "inspection_id": str(inspection.id),
            "work_id": str(inspection.work_id),
            "mandal_id": str(inspection.work.mandal_id),
            "decision": "accepted",
            "reviewer_user_id": str(current_user.user.id),
            "assigned_officer_id": str(inspection.work.assigned_officer_id) if inspection.work.assigned_officer_id else None,
            "responsible_officer_ids": [
                str(row.officer_id)
                for row in self.db.scalars(
                    select(__import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer).where(
                        __import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer.work_id == inspection.work_id,
                        __import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer.deleted_at.is_(None),
                    )
                )
            ],
        })
        return decision

    def return_inspection(
        self,
        inspection_id: UUID,
        current_user,
        data: ReturnRequest,
        ip_address: str | None,
    ) -> ReviewDecision:
        self._reviewer(current_user)
        inspection = self._inspection(inspection_id, current_user)
        if inspection.review_status != "pending_review":
            raise HTTPException(status_code=409, detail="Inspection is not pending review")
        if data.correction_deadline <= datetime.now(UTC):
            raise HTTPException(status_code=422, detail="Correction deadline must be future")
        now = datetime.now(UTC)
        decision = ReviewDecision(
            inspection_id=inspection.id,
            comparison_id=None,
            reviewer_user_id=current_user.user.id,
            decision="returned",
            comments=data.reviewer_comments,
            return_reason=data.return_reason,
            correction_deadline=data.correction_deadline,
            reviewer_comments=data.reviewer_comments,
            review_status="returned",
        )
        inspection.review_status = "returned"
        inspection.returned_at = now
        inspection.correction_deadline = data.correction_deadline
        self.db.add(decision)
        self._notify(
            user_id=inspection.inspector_user_id,
            notification_type="inspection_returned",
            title="Inspection returned",
            message="Your inspection was returned for correction.",
            payload={
                "inspection_id": str(inspection.id),
                "return_reason": data.return_reason,
                "correction_deadline": data.correction_deadline.isoformat(),
            },
        )
        record_audit(
            self.db,
            action="inspection_returned",
            entity_type="inspection",
            entity_id=inspection.id,
            actor_user_id=current_user.user.id,
            ip_address=ip_address,
            new_values={
                "review_status": "returned",
                "return_reason": data.return_reason,
                "correction_deadline": data.correction_deadline.isoformat(),
            },
        )
        self.db.commit()
        self.db.refresh(decision)
        publish_event({
            "type": "review_decision",
            "inspection_id": str(inspection.id),
            "work_id": str(inspection.work_id),
            "mandal_id": str(inspection.work.mandal_id),
            "decision": "returned",
            "reviewer_user_id": str(current_user.user.id),
            "assigned_officer_id": str(inspection.work.assigned_officer_id) if inspection.work.assigned_officer_id else None,
            "responsible_officer_ids": [
                str(row.officer_id)
                for row in self.db.scalars(
                    select(__import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer).where(
                        __import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer.work_id == inspection.work_id,
                        __import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer.deleted_at.is_(None),
                    )
                )
            ],
        })
        return decision

    def detail(self, inspection_id: UUID, current_user) -> dict:
        inspection = self._inspection(inspection_id, current_user)
        previous = self.db.scalars(
            select(Inspection)
            .where(
                Inspection.work_id == inspection.work_id,
                Inspection.device_timestamp < inspection.device_timestamp,
                Inspection.deleted_at.is_(None),
            )
            .order_by(Inspection.device_timestamp.desc())
        ).first()
        comparison = self.db.scalars(
            select(AIComparison)
            .where(AIComparison.inspection_id == inspection.id)
            .order_by(AIComparison.comparison_at.desc())
        ).first()
        decisions = list(
            self.db.scalars(
                select(ReviewDecision)
                .where(ReviewDecision.inspection_id == inspection.id)
                .order_by(ReviewDecision.created_at.asc())
            )
        )
        return {
            "inspection": inspection,
            "previous": previous,
            "comparison": comparison,
            "decisions": decisions,
        }

    def history(
        self,
        current_user,
        *,
        inspection_id: UUID | None,
        skip: int,
        limit: int,
    ) -> tuple[list[ReviewDecision], int]:
        statement = select(ReviewDecision)
        if inspection_id:
            statement = statement.where(ReviewDecision.inspection_id == inspection_id)
        decisions = list(
            self.db.scalars(statement.order_by(ReviewDecision.created_at.desc()))
        )
        decisions = [
            decision
            for decision in decisions
            if (
                (inspection := self.db.get(Inspection, decision.inspection_id))
                is not None
                and work_in_scope(self.db, current_user, inspection.work)
            )
        ]
        return decisions[skip : skip + limit], len(decisions)
