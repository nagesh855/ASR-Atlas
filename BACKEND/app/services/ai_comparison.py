from datetime import UTC, datetime
from decimal import Decimal
from math import asin, cos, radians, sin, sqrt
from uuid import UUID
import httpx

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import (
    AIComparison,
    Inspection,
    InspectionImage,
    ReviewDecision,
)
from app.security.image_analysis import (
    hash_distance,
    image_quality,
    perceptual_hash,
)
from app.security.work_scope import work_in_scope
from app.services.gemini_vision import gemini_compare
from app.services.storage import StorageError, get_storage
from app.services.event_bus import publish_event


def _haversine_meters(left, right) -> float:
    lat1, lon1 = left
    lat2, lon2 = right
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 6371000 * 2 * asin(sqrt(a))


def _point(image: InspectionImage):
    from geoalchemy2.shape import to_shape
    if image.geom is None:
        return None
    point = to_shape(image.geom)
    return point.y, point.x


def _pixel_difference(previous: bytes, current: bytes) -> float:
    from PIL import Image
    from io import BytesIO
    import numpy as np
    previous_array = np.asarray(Image.open(BytesIO(previous)).convert("RGB").resize((256, 256)))
    current_array = np.asarray(Image.open(BytesIO(current)).convert("RGB").resize((256, 256)))
    return float(np.mean(np.abs(previous_array.astype(float) - current_array.astype(float))))


def _local_category(previous: bytes, current: bytes, quality: dict) -> tuple[str, str]:
    if not quality["current"].get("suitable", True) or not quality["previous"].get(
        "suitable", True
    ):
        return "cannot_compare", "Image quality validation failed."
    pixel_diff = _pixel_difference(previous, current)
    current_quality = quality["current"]
    previous_quality = quality["previous"]
    brightness_change = abs(current_quality["brightness"] - previous_quality["brightness"])
    contrast_change = abs(current_quality["contrast"] - previous_quality["contrast"])
    if pixel_diff < 8:
        return "no_visible_change", "Low pixel difference indicates no visible change."
    if brightness_change > 20 or contrast_change > 20:
        return "possible_damage", "Significant brightness/contrast change may indicate damage."
    if pixel_diff >= 8:
        return "visible_progress", "Significant visual change indicates visible progress."
    return "cannot_compare", "Local comparison was inconclusive."


class AIComparisonService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.storage = get_storage()

    def _current_image(self, inspection: Inspection) -> InspectionImage:
        image = self.db.scalars(
            select(InspectionImage).where(
                InspectionImage.inspection_id == inspection.id,
                InspectionImage.image_role == "current",
                InspectionImage.deleted_at.is_(None),
            )
        ).first()
        if image is None:
            raise HTTPException(status_code=404, detail="Current inspection image not found")
        return image

    def _previous_image(self, current: Inspection) -> InspectionImage | None:
        previous_image = self.db.scalars(
            select(InspectionImage)
            .join(Inspection, Inspection.id == InspectionImage.inspection_id)
            .where(
                Inspection.work_id == current.work_id,
                Inspection.device_timestamp < current.device_timestamp,
                Inspection.deleted_at.is_(None),
                InspectionImage.image_role == "current",
                InspectionImage.deleted_at.is_(None),
            )
            .order_by(Inspection.device_timestamp.desc())
        ).first()
        return previous_image

    def _baseline(self, work_id: UUID) -> InspectionImage | None:
        return self.db.scalars(
            select(InspectionImage)
            .join(Inspection, Inspection.id == InspectionImage.inspection_id)
            .where(
                Inspection.work_id == work_id,
                InspectionImage.is_baseline.is_(True),
                InspectionImage.deleted_at.is_(None),
            )
            .order_by(Inspection.device_timestamp.asc())
        ).first()

    def _quality(self, image: InspectionImage) -> dict:
        content = self.storage.get(image.storage_uri)
        quality = image_quality(content)
        quality["perceptual_hash"] = perceptual_hash(content)
        return quality

    def _save_comparison(
        self,
        *,
        current_inspection: Inspection,
        current_image: InspectionImage,
        previous_image: InspectionImage | None,
        category: str,
        explanation: str,
        provider: str,
        model_version: str | None,
        quality_information: dict,
        previous_quality: dict | None,
        current_quality: dict,
        viewpoint_match: bool | None,
        viewpoint_distance: float | None,
        hash_distance_value: int | None,
        gap_days: int | None,
    ) -> AIComparison:
        comparison = AIComparison(
            inspection_id=current_inspection.id,
            previous_image_id=previous_image.id if previous_image else None,
            current_image_id=current_image.id,
            result_category=category,
            explanation=explanation,
            provider=provider,
            model_version=model_version,
            comparison_at=datetime.now(UTC),
            quality_information=quality_information,
            previous_sha256=previous_quality["sha256"] if previous_quality else None,
            current_sha256=current_quality["sha256"],
            viewpoint_match=viewpoint_match,
            viewpoint_distance_meters=(
                Decimal(str(round(viewpoint_distance, 2)))
                if viewpoint_distance is not None
                else None
            ),
            perceptual_hash_distance=hash_distance_value,
            inspection_gap_days=gap_days,
        )
        self.db.add(comparison)
        self.db.commit()
        self.db.refresh(comparison)
        publish_event({
            "type": "ai_comparison",
            "inspection_id": str(comparison.inspection_id),
            "work_id": str(comparison.inspection.work_id),
            "mandal_id": str(comparison.inspection.work.mandal_id),
            "result_category": comparison.result_category,
            "assigned_officer_id": str(comparison.inspection.work.assigned_officer_id) if comparison.inspection.work.assigned_officer_id else None,
            "responsible_officer_ids": [
                str(row.officer_id)
                for row in self.db.scalars(
                    select(__import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer).where(
                        __import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer.work_id == comparison.inspection.work_id,
                        __import__("app.db.models", fromlist=["WorkResponsibleOfficer"]).WorkResponsibleOfficer.deleted_at.is_(None),
                    )
                )
            ],
        })
        return comparison

    def compare(self, inspection_id: UUID, current_user, force: bool = False) -> AIComparison:
        inspection = self.db.get(Inspection, inspection_id)
        if inspection is None or inspection.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Inspection not found")
        work = inspection.work
        if not work_in_scope(self.db, current_user, work):
            raise HTTPException(status_code=403, detail="Inspection outside jurisdiction")
        existing = self.db.scalars(
            select(AIComparison)
            .where(AIComparison.inspection_id == inspection_id)
            .order_by(AIComparison.comparison_at.desc())
        ).first()
        if existing is not None and not force:
            return existing
        current_image = self._current_image(inspection)
        current_quality = self._quality(current_image)
        current_image.perceptual_hash = current_quality["perceptual_hash"]
        current_image.is_baseline = current_image.is_baseline or False
        if not current_quality["suitable"]:
            comparison = self._save_comparison(
                current_inspection=inspection,
                current_image=current_image,
                previous_image=None,
                category="cannot_compare",
                explanation="Current image failed quality validation.",
                provider="local_cv",
                model_version="quality-v1",
                quality_information={"current": current_quality},
                previous_quality=None,
                current_quality=current_quality,
                viewpoint_match=None,
                viewpoint_distance=None,
                hash_distance_value=None,
                gap_days=None,
            )
            return comparison
        baseline = self._baseline(inspection.work_id)
        previous = self._previous_image(inspection)
        if previous is None and baseline is None:
            current_image.is_baseline = True
            current_image.baseline_key = f"work:{inspection.work_id}"
            self.db.commit()
            return self._save_comparison(
                current_inspection=inspection,
                current_image=current_image,
                previous_image=None,
                category="cannot_compare",
                explanation="No baseline existed; this suitable image was saved as the baseline.",
                provider="local_cv",
                model_version="baseline-v1",
                quality_information={"current": current_quality},
                previous_quality=None,
                current_quality=current_quality,
                viewpoint_match=None,
                viewpoint_distance=None,
                hash_distance_value=None,
                gap_days=None,
            )
        if previous is None:
            previous = baseline
            if previous is not None:
                missing_previous_explanation = (
                    "No previous inspection image was available; baseline used."
                )
            else:
                missing_previous_explanation = (
                    "No previous inspection image or baseline was available."
                )
        else:
            missing_previous_explanation = None
        previous_quality = self._quality(previous)
        previous.perceptual_hash = previous_quality["perceptual_hash"]
        if not previous_quality["suitable"]:
            return self._save_comparison(
                current_inspection=inspection,
                current_image=current_image,
                previous_image=previous,
                category="cannot_compare",
                explanation="Previous image failed quality validation.",
                provider="local_cv",
                model_version="quality-v1",
                quality_information={"previous": previous_quality, "current": current_quality},
                previous_quality=previous_quality,
                current_quality=current_quality,
                viewpoint_match=None,
                viewpoint_distance=None,
                hash_distance_value=None,
                gap_days=None,
            )
        current_point = _point(current_image)
        previous_point = _point(previous)
        distance = (
            _haversine_meters(previous_point, current_point)
            if previous_point and current_point
            else None
        )
        hash_distance_value = hash_distance(
            previous_quality["perceptual_hash"],
            current_quality["perceptual_hash"],
        )
        viewpoint_match = (
            distance is not None
            and distance <= 50
            and hash_distance_value <= 10
        )
        gap_days = None
        if previous.inspection.device_timestamp:
            gap_days = (inspection.device_timestamp - previous.inspection.device_timestamp).days
        if not viewpoint_match:
            return self._save_comparison(
                current_inspection=inspection,
                current_image=current_image,
                previous_image=previous,
                category="cannot_compare",
                explanation=(
                    "Viewpoint mismatch; comparison was not performed."
                    + (
                        f" {missing_previous_explanation}"
                        if missing_previous_explanation
                        else ""
                    )
                    + (f" Actual inspection gap: {gap_days} days." if gap_days is not None else "")
                ),
                provider="local_cv",
                model_version="viewpoint-v1",
                quality_information={"previous": previous_quality, "current": current_quality},
                previous_quality=previous_quality,
                current_quality=current_quality,
                viewpoint_match=False,
                viewpoint_distance=distance,
                hash_distance_value=hash_distance_value,
                gap_days=gap_days,
            )
        settings = get_settings()
        if settings.gemini_approved:
            try:
                previous_content = self.storage.get(previous.storage_uri)
                current_content = self.storage.get(current_image.storage_uri)
                gemini = gemini_compare(
                    previous_content,
                    current_content,
                    previous_mime=previous.image_mime_type or "image/jpeg",
                    current_mime=current_image.image_mime_type or "image/jpeg",
                )
                category = gemini["category"]
                explanation = gemini["explanation"]
                provider = "gemini"
                model_version = settings.gemini_model
            except (
                httpx.HTTPError,
                RuntimeError,
                KeyError,
                IndexError,
                TypeError,
                ValueError,
                StorageError,
            ) as exc:
                category = "cannot_compare"
                explanation = f"Gemini comparison failed: {exc}"
                provider = "gemini"
                model_version = settings.gemini_model
        else:
            category, explanation = _local_category(
                self.storage.get(previous.storage_uri),
                self.storage.get(current_image.storage_uri),
                {"previous": previous_quality, "current": current_quality},
            )
            provider = "local_cv"
            model_version = "opencv-pillow-v1"
        if gap_days is not None:
            explanation += f" Actual inspection gap: {gap_days} days."
        if missing_previous_explanation:
            explanation += f" {missing_previous_explanation}"
        return self._save_comparison(
            current_inspection=inspection,
            current_image=current_image,
            previous_image=previous,
            category=category,
            explanation=explanation,
            provider=provider,
            model_version=model_version,
            quality_information={"previous": previous_quality, "current": current_quality},
            previous_quality=previous_quality,
            current_quality=current_quality,
            viewpoint_match=True,
            viewpoint_distance=distance,
            hash_distance_value=hash_distance_value,
            gap_days=gap_days,
        )
