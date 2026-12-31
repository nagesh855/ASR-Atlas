from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api.v1.endpoints import water_jjm
from app.db.base import Base
from app.db import models
from app.schemas.sidebar import SettingUpsert, TrackingCreate, WeeklyCameraSubmit
from app.services.event_bus import Connection


def test_sidebar_metadata_tables_and_quality_column() -> None:
    assert {
        "user_settings",
        "field_location_updates",
        "weekly_camera_captures",
        "water_jjm_assets",
    }.issubset(Base.metadata.tables)
    assert "quality_information" in models.InspectionImage.__table__.c
    assert "geom" in models.FieldLocationUpdate.__table__.c
    assert "geom" in models.WeeklyCameraCapture.__table__.c
    assert "geom" in models.WaterJJMAsset.__table__.c


def test_sidebar_schemas_validate_coordinates_and_camera_source() -> None:
    with pytest.raises(ValidationError):
        TrackingCreate(
            work_id=uuid4(),
            device_uuid=uuid4(),
            device_timestamp="2026-12-31T12:00:00Z",
            latitude=91,
            longitude=82,
        )
    with pytest.raises(ValidationError):
        WeeklyCameraSubmit(
            work_id=uuid4(),
            user_id=uuid4(),
            device_uuid=uuid4(),
            device_timestamp="2026-12-31T12:00:00Z",
            week_start="2026-12-28",
            capture_source="gallery",
        )
    SettingUpsert(key="map", value={"layer": "roads"})


def test_inspection_status_event_exact_user_filter() -> None:
    user_id = uuid4()
    connection = Connection(
        websocket=None,
        user_id=user_id,
        role_code="field_engineer",
        officer_id=None,
        scope={"mandal": set(), "gram_panchayat": set(), "habitation": set()},
    )
    from app.services.event_bus import ConnectionManager
    manager = ConnectionManager()
    assert manager._allowed(
        connection,
        {"type": "inspection_status", "user_id": str(user_id)},
    )
    assert not manager._allowed(
        connection,
        {"type": "inspection_status", "user_id": str(uuid4())},
    )


def test_water_jjm_work_only_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    scope_mandal = uuid4()
    work_id = uuid4()
    current_user = SimpleNamespace(
        role=SimpleNamespace(code="field_engineer"),
    )
    db = SimpleNamespace(get=lambda model, value: SimpleNamespace(id=work_id))
    monkeypatch.setattr(
        water_jjm,
        "allowed_scope_ids",
        lambda db, user: {
            "mandal": {scope_mandal},
            "gram_panchayat": set(),
            "habitation": set(),
        },
    )
    monkeypatch.setattr(water_jjm, "work_in_scope", lambda db, user, work: True)
    water_jjm._validate_scope(
        db,
        current_user,
        SimpleNamespace(
            mandal_id=None,
            gram_panchayat_id=None,
            habitation_id=None,
            work_id=work_id,
        ),
    )
    monkeypatch.setattr(water_jjm, "work_in_scope", lambda db, user, work: False)
    with pytest.raises(HTTPException) as exc:
        water_jjm._validate_scope(
            db,
            current_user,
            SimpleNamespace(
                mandal_id=None,
                gram_panchayat_id=None,
                habitation_id=None,
                work_id=work_id,
            ),
        )
    assert exc.value.status_code == 403
