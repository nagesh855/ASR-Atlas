from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.schemas.reviews import AcceptRequest, ReturnRequest


def test_return_requires_reason_and_deadline() -> None:
    with pytest.raises(ValidationError):
        ReturnRequest(
            correction_deadline=datetime.now(UTC) + timedelta(days=2),
        )
    with pytest.raises(ValidationError):
        ReturnRequest(
            return_reason="Correct the inspection",
        )
    request = ReturnRequest(
        return_reason="Correct the inspection",
        correction_deadline=datetime.now(UTC) + timedelta(days=2),
        reviewer_comments="Re-capture from the same viewpoint.",
    )
    assert request.return_reason == "Correct the inspection"
    assert request.correction_deadline > datetime.now(UTC)


def test_accept_comments_optional() -> None:
    request = AcceptRequest()
    assert request.reviewer_comments is None
