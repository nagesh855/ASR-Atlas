from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.db.models import Inspection, Work
from app.security.work_scope import work_in_scope
from app.services.finance import FinanceService
from app.services.notifications import NotificationService


class AssistantService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def query(self, current_user, query: str, language: str = "en") -> dict:
        text = query.strip()
        lower = text.lower()
        if lower.startswith("work ") or lower.startswith("work:"):
            value = text.split(":", 1)[-1].split(" ", 1)[-1].strip()
            try:
                work_id = UUID(value)
            except ValueError:
                return {"answer": self._fallback(language, "work_uuid"), "source": "fallback"}
            work = self.db.get(Work, work_id)
            if work is None or not work_in_scope(self.db, current_user, work):
                return {"answer": self._fallback(language, "unavailable"), "source": "fallback"}
            return {
                "answer": self._answer(
                    language,
                    f"Work {work.work_code}: {work.name}. Status: {work.status}. "
                    f"Handover: {work.handover_status}.",
                ),
                "source": "authorized_backend",
                "work_id": str(work.id),
            }
        if lower.startswith("inspection ") or lower.startswith("inspection:"):
            value = text.split(":", 1)[-1].split(" ", 1)[-1].strip()
            try:
                inspection_id = UUID(value)
            except ValueError:
                return {"answer": self._fallback(language, "inspection_uuid"), "source": "fallback"}
            inspection = self.db.get(Inspection, inspection_id)
            if inspection is None or not work_in_scope(
                self.db, current_user, inspection.work
            ):
                return {"answer": self._fallback(language, "unavailable"), "source": "fallback"}
            return {
                "answer": self._answer(
                    language,
                    f"Inspection {inspection.inspection_uuid} status: "
                    f"{inspection.review_status}. Sync status: {inspection.sync_status}.",
                ),
                "source": "authorized_backend",
                "inspection_id": str(inspection.id),
            }
        if lower.startswith("financial summary ") or lower.startswith("finance "):
            value = text.split(" ", 2)[-1].strip()
            try:
                work_id = UUID(value)
            except ValueError:
                return {"answer": self._fallback(language, "work_uuid"), "source": "fallback"}
            try:
                summary = FinanceService(self.db).summary(work_id, current_user)
            except HTTPException:
                return {"answer": self._fallback(language, "unavailable"), "source": "fallback"}
            return {
                "answer": self._answer(
                    language,
                    f"Certified payment total: {summary['certified_payment_total']}. "
                    f"Pending certified payment: {summary['pending_certified_payment']}.",
                ),
                "source": "authorized_backend",
                "work_id": str(work_id),
            }
        if "notification" in lower:
            notifications = NotificationService(self.db).list(current_user.id, True)
            return {
                "answer": self._answer(
                    language,
                    f"You have {len(notifications)} unread notifications."
                    if notifications
                    else "You have no unread notifications.",
                ),
                "source": "authorized_backend",
            }
        return {
            "answer": self._answer(
                language,
                "I can answer authorized work, inspection, financial summary, "
                "and notification questions. Please specify the UUID.",
            ),
            "source": "fallback",
        }

    def _answer(self, language: str, text: str) -> str:
        if language == "te":
            return f"తెలుగు: {text}"
        if language == "hi":
            return f"हिंदी: {text}"
        return text

    def _fallback(self, language: str, kind: str) -> str:
        templates = {
            "work_uuid": {
                "en": "Please provide a valid work UUID.",
                "te": "దయచేసి చెల్లుబాటు అయ్యే work UUID ఇవ్వండి.",
                "hi": "कृपया वैध work UUID दें।",
            },
            "inspection_uuid": {
                "en": "Please provide a valid inspection UUID.",
                "te": "దయచేసి చెల్లుబాటు అయ్యే inspection UUID ఇవ్వండి.",
                "hi": "कृपया वैध inspection UUID दें।",
            },
            "unavailable": {
                "en": "That information is unavailable or outside your jurisdiction.",
                "te": "ఆ సమాచారం అందుబాటులో లేదు లేదా మీ అధికార పరిధిలో లేదు.",
                "hi": "यह जानकारी उपलब्ध नहीं है या आपके अधिकार क्षेत्र से बाहर है।",
            },
        }
        return templates[kind][language]
