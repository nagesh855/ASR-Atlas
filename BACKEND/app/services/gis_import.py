from __future__ import annotations

import io
import json
import tempfile
from hashlib import sha256
from pathlib import Path
from uuid import UUID

import pandas as pd
from shapely.geometry import shape
from shapely.validation import explain_validity
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    Building,
    GramPanchayat,
    Habitation,
    ImportRecord,
    Mandal,
    Road,
    Structure,
)

try:
    import geopandas as gpd
except ImportError:
    gpd = None


SUPPORTED_FORMATS = {"geojson": "geojson", "json": "geojson", "kml": "kml", "xlsx": "excel", "xls": "excel"}
TARGET_MODELS = {
    "mandals": Mandal,
    "gram_panchayats": GramPanchayat,
    "habitations": Habitation,
    "roads": Road,
    "buildings": Building,
    "structures": Structure,
}


def _normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    frame.columns = [str(column).strip().lower().replace(" ", "_") for column in frame.columns]
    return frame


def _load_file(content: bytes, filename: str) -> gpd.GeoDataFrame:
    suffix = Path(filename).suffix.lower().lstrip(".")
    source_format = SUPPORTED_FORMATS.get(suffix)
    if source_format is None:
        raise ValueError("Unsupported file format")
    buffer = io.BytesIO(content)
    if source_format == "geojson":
        if gpd is not None:
            return gpd.read_file(buffer)
        data = json.loads(content.decode("utf-8"))
        features = data.get("features", [])
        rows = []
        for feature in features:
            row = dict(feature.get("properties", {}))
            row["geometry"] = shape(feature.get("geometry"))
            rows.append(row)
        return pd.DataFrame(rows)
    if source_format == "kml":
        if gpd is not None:
            with tempfile.NamedTemporaryFile(suffix=".kml", delete=False) as temp:
                temp.write(content)
                path = temp.name
            try:
                return gpd.read_file(path, driver="KML")
            finally:
                Path(path).unlink(missing_ok=True)
        from xml.etree import ElementTree
        root = ElementTree.fromstring(content)
        rows = []
        for placemark in root.iter():
            if placemark.tag.endswith("Placemark"):
                name = next(
                    (item.text for item in placemark.iter() if item.tag.endswith("name")),
                    "",
                )
                coordinates = next(
                    (
                        item.text
                        for item in placemark.iter()
                        if item.tag.endswith("coordinates")
                    ),
                    "",
                )
                points = [
                    tuple(float(value) for value in item.strip().split(",")[:2])
                    for item in coordinates.strip().split()
                    if item.strip()
                ]
                if not points:
                    continue
                from shapely.geometry import LineString, Point
                geometry = Point(points[0]) if len(points) == 1 else LineString(points)
                rows.append({"name": name, "geometry": geometry})
        return pd.DataFrame(rows)
    frame = pd.read_excel(buffer, sheet_name=0)
    frame = _normalize_columns(frame)
    if "longitude" not in frame and "lon" not in frame:
        raise ValueError("Excel requires longitude/lon column")
    if "latitude" not in frame and "lat" not in frame:
        raise ValueError("Excel requires latitude/lat column")
    lon = frame.get("longitude", frame.get("lon"))
    lat = frame.get("latitude", frame.get("lat"))
    from shapely.geometry import Point
    frame["geometry"] = [Point(float(x), float(y)) for x, y in zip(lon, lat, strict=True)]
    if gpd is not None:
        return gpd.GeoDataFrame(frame, geometry="geometry", crs="EPSG:4326")
    return frame


def _validate_geometry(value) -> tuple[bool, str | None]:
    try:
        geom = shape(value) if isinstance(value, dict) else value
        if geom is None or geom.is_empty:
            return False, "Empty geometry"
        if not geom.is_valid:
            return False, explain_validity(geom)
        if geom.geom_type not in {"Point", "LineString", "Polygon", "MultiPolygon"}:
            return False, f"Unsupported geometry type {geom.geom_type}"
        bounds = geom.bounds
        if bounds[0] < -180 or bounds[2] > 180 or bounds[1] < -90 or bounds[3] > 90:
            return False, "Coordinates outside WGS84 bounds"
        return True, None
    except Exception as exc:
        return False, str(exc)


def import_file(
    db: Session,
    *,
    content: bytes,
    filename: str,
    target_entity: str,
    actor_user_id: UUID | None,
) -> ImportRecord:
    if target_entity not in TARGET_MODELS:
        raise ValueError("Unsupported target entity")
    suffix = Path(filename).suffix.lower().lstrip(".")
    source_format = SUPPORTED_FORMATS.get(suffix)
    if source_format is None:
        raise ValueError("Unsupported file format")
    record = ImportRecord(
        source_filename=filename,
        source_format=source_format,
        target_entity=target_entity,
        status="pending",
        actor_user_id=actor_user_id,
        source_sha256=sha256(content).hexdigest(),
    )
    db.add(record)
    db.flush()
    try:
        existing = db.scalars(
            select(ImportRecord.id).where(
                ImportRecord.source_sha256 == record.source_sha256,
                ImportRecord.target_entity == target_entity,
                ImportRecord.status == "completed",
            )
        ).first()
        if existing is not None:
            record.status = "rejected"
            record.errors = [{"error": "Duplicate source file"}]
            record.summary = {"duplicate_of": str(existing)}
            db.commit()
            return record
        frame = _load_file(content, filename)
        if getattr(frame, "crs", None):
            frame = frame.to_crs("EPSG:4326")
        record.rows_total = len(frame)
        errors = []
        imported = 0
        model = TARGET_MODELS[target_entity]
        for row_number, (_, row) in enumerate(frame.iterrows(), start=2):
            valid, error = _validate_geometry(row.geometry)
            if not valid:
                errors.append({"row": row_number, "error": error})
                continue
            code = str(row.get("code", row.get("id", ""))).strip()
            name = str(row.get("name", "")).strip()
            if not code or not name:
                errors.append({"row": row_number, "error": "code and name are required"})
                continue
            duplicate = None
            if target_entity in {"mandals", "gram_panchayats", "habitations"}:
                duplicate = db.scalars(
                    select(model.id).where(model.code == code).limit(1)
                ).first()
            if duplicate is not None:
                errors.append({"row": row_number, "error": "duplicate code"})
                continue
            if target_entity == "mandals":
                from app.db.models import Jurisdiction
                jurisdiction = db.scalars(select(Jurisdiction.id).limit(1)).first()
                if jurisdiction is None:
                    errors.append({"row": row_number, "error": "No jurisdiction exists"})
                    continue
                obj = Mandal(code=code, name=name, jurisdiction_id=jurisdiction, geom=row.geometry.wkt)
            elif target_entity == "gram_panchayats":
                mandal_code = str(row.get("mandal_code", "")).strip()
                mandal = db.scalars(select(Mandal).where(Mandal.code == mandal_code)).first()
                if mandal is None:
                    errors.append({"row": row_number, "error": "mandal_code not found"})
                    continue
                obj = GramPanchayat(code=code, name=name, mandal_id=mandal.id, geom=row.geometry.wkt)
            elif target_entity == "habitations":
                gp_code = str(row.get("gram_panchayat_code", "")).strip()
                gp = db.scalars(select(GramPanchayat).where(GramPanchayat.code == gp_code)).first()
                if gp is None:
                    errors.append({"row": row_number, "error": "gram_panchayat_code not found"})
                    continue
                obj = Habitation(
                    code=code,
                    name=name,
                    gram_panchayat_id=gp.id,
                    doli_status=str(row.get("doli_status", "")) or None,
                    no_linked_work=bool(row.get("no_linked_work", False)),
                    no_road_work=bool(row.get("no_road_work", False)),
                    suspected_no_road=bool(row.get("suspected_no_road", False)),
                    geom=row.geometry.wkt,
                )
            elif target_entity == "roads":
                obj = Road(name=name, geom=row.geometry.wkt, properties=row.drop(["geometry"]).to_dict())
            elif target_entity == "buildings":
                obj = Building(name=name, geom=row.geometry.wkt, properties=row.drop(["geometry"]).to_dict())
            else:
                obj = Structure(name=name, geom=row.geometry.wkt, properties=row.drop(["geometry"]).to_dict())
            db.add(obj)
            imported += 1
        record.rows_imported = imported
        record.rows_rejected = len(errors)
        record.errors = errors
        record.summary = {"source_format": source_format, "target_entity": target_entity}
        record.status = "completed" if imported else "rejected"
        from app.security.audit import record_audit
        record_audit(
            db,
            action="gis_import_completed",
            entity_type="import_record",
            entity_id=record.id,
            actor_user_id=actor_user_id,
            ip_address=None,
            new_values={
                "target_entity": target_entity,
                "rows_imported": imported,
                "rows_rejected": len(errors),
            },
        )
        db.commit()
        return record
    except Exception as exc:
        db.rollback()
        db.add(record)
        record.status = "failed"
        record.errors = [{"error": str(exc)}]
        from app.security.audit import record_audit
        record_audit(
            db,
            action="gis_import_failed",
            entity_type="import_record",
            entity_id=record.id,
            actor_user_id=actor_user_id,
            ip_address=None,
            new_values={"error": str(exc)},
        )
        db.commit()
        return record
