from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from hashlib import sha256
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from geoalchemy2.elements import WKTElement
from shapely.geometry import (
    GeometryCollection,
    LineString,
    MultiLineString,
    MultiPoint,
    MultiPolygon,
    Point,
    Polygon,
)
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    GramPanchayat,
    Habitation,
    ImportRecord,
    Jurisdiction,
    Mandal,
    OfficialSourceFeature,
)

KML_NAMESPACE = "{http://www.opengis.net/kml/2.2}"
DEFAULT_SOURCE_FILES = (
    ("ASR_Mandal_Boundaries.kml", "boundaries"),
    ("ASR_Village_Boundaries.kml", "boundaries"),
    ("ITDA Paderu Atlas.kml", "atlas_original"),
    ("ITDA Paderu Atlas (12) (1) (1).kml", "atlas_alternate"),
    ("ASR_Mandal_GP_Habitation_Assets_Roads.xlsx", "workbook"),
)
MANDAL_ALIASES = {
    "chinthapalli": "chintapalli",
    "gudemkothaveedhi": "gkveedhi",
    "gkveedhi": "gkveedhi",
    "munchangiput": "munchingiputtu",
}
MANDAL_KEYS = {
    "ananthagiri",
    "arakuvalley",
    "chintapalli",
    "dumbriguda",
    "gmadugula",
    "gkveedhi",
    "hukumpeta",
    "koyyuru",
    "munchingiputtu",
    "paderu",
    "pedabayalu",
}


@dataclass
class SourceFeatureInput:
    source_key: str
    source_group: str
    source_layer: str
    source_name: str | None
    source_path: str | None
    properties: dict[str, Any]
    geometry: BaseGeometry | None = None
    mandal_name: str | None = None
    gram_panchayat_name: str | None = None
    habitation_name: str | None = None
    needs_field_verification: bool = False
    quality_flags: list[str] = field(default_factory=list)


def _location_key(value: str | None) -> str:
    if not value:
        return ""
    without_count = re.sub(r"\s*\([^)]*\)", "", value)
    key = re.sub(r"[^a-z0-9]", "", without_count.lower())
    for suffix in ("mandal", "gram panchayat", "gp", "village"):
        suffix_key = re.sub(r"[^a-z0-9]", "", suffix)
        if key.endswith(suffix_key):
            key = key[: -len(suffix_key)]
            break
    return MANDAL_ALIASES.get(key, key)


def _coordinate_list(element: ElementTree.Element) -> list[tuple[float, float]]:
    text = element.findtext(f"{KML_NAMESPACE}coordinates") or ""
    points: list[tuple[float, float]] = []
    for item in text.split():
        values = item.split(",")
        if len(values) < 2:
            raise ValueError(f"Invalid KML coordinate: {item}")
        points.append((float(values[0]), float(values[1])))
    return points


def _kml_geometry(element: ElementTree.Element) -> BaseGeometry | None:
    tag = element.tag.rsplit("}", 1)[-1]
    if tag == "Point":
        points = _coordinate_list(element)
        return Point(points[0]) if points else None
    if tag in {"LineString", "LinearRing"}:
        points = _coordinate_list(element)
        return LineString(points) if len(points) >= 2 else None
    if tag == "Polygon":
        outer = element.find(f"{KML_NAMESPACE}outerBoundaryIs/{KML_NAMESPACE}LinearRing")
        exterior = _coordinate_list(outer) if outer is not None else []
        if len(exterior) < 4:
            return None
        interiors = [
            _coordinate_list(ring)
            for ring in element.findall(
                f"{KML_NAMESPACE}innerBoundaryIs/{KML_NAMESPACE}LinearRing"
            )
        ]
        return Polygon(exterior, [ring for ring in interiors if len(ring) >= 4])
    if tag == "MultiGeometry":
        geometries = [
            geometry
            for child in element
            if (geometry := _kml_geometry(child)) is not None
        ]
        if not geometries:
            return None
        if len(geometries) == 1:
            return geometries[0]
        geometry_types = {geometry.geom_type for geometry in geometries}
        if geometry_types == {"Point"}:
            return MultiPoint(geometries)
        if geometry_types == {"LineString"}:
            return MultiLineString(geometries)
        if geometry_types == {"Polygon"}:
            return MultiPolygon(geometries)
        return GeometryCollection(geometries)
    return None


def parse_kml(
    content: bytes,
    *,
    filename: str,
    source_group: str,
) -> list[SourceFeatureInput]:
    root = ElementTree.fromstring(content)
    features: list[SourceFeatureInput] = []

    def visit(container: ElementTree.Element, path: tuple[str, ...] = ()) -> None:
        for child in container:
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "Folder":
                folder_name = (child.findtext(f"{KML_NAMESPACE}name") or "").strip()
                visit(child, path + ((folder_name,) if folder_name else ()))
            elif tag == "Placemark":
                index = len(features) + 1
                name = (child.findtext(f"{KML_NAMESPACE}name") or "").strip() or None
                description = child.findtext(f"{KML_NAMESPACE}description")
                geometry = next(
                    (
                        result
                        for element in child
                        if (result := _kml_geometry(element)) is not None
                    ),
                    None,
                )
                extended_data: dict[str, str] = {}
                for data in child.iter():
                    if data.tag.rsplit("}", 1)[-1] in {"Data", "SimpleData"}:
                        key = data.attrib.get("name")
                        value = next(
                            (
                                (value_element.text or "").strip()
                                for value_element in data
                                if value_element.tag.rsplit("}", 1)[-1] == "value"
                            ),
                            (data.text or "").strip(),
                        )
                        if key:
                            extended_data[key] = value
                features.append(
                    SourceFeatureInput(
                        source_key=f"placemark:{index}",
                        source_group=source_group,
                        source_layer=Path(filename).stem,
                        source_name=name,
                        source_path=" / ".join(path) or None,
                        properties={
                            "description": description,
                            "extended_data": extended_data,
                            "style_url": child.findtext(f"{KML_NAMESPACE}styleUrl"),
                        },
                        geometry=geometry,
                        mandal_name=(
                            name
                            if source_group == "boundaries"
                            and Path(filename).stem == "ASR_Mandal_Boundaries"
                            else next(
                                (
                                    segment
                                    for segment in reversed(path)
                                    if _location_key(segment) in MANDAL_KEYS
                                ),
                                None,
                            )
                        ),
                    )
                )
            elif tag in {"Document", "kml"}:
                visit(child, path)

    visit(root)
    return features


def _json_value(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def _normalized_header(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value or "").strip().lower()).strip("_")


def _get_value(values: dict[str, Any], *keys: str) -> Any:
    return next((values[key] for key in keys if values.get(key) not in (None, "")), None)


def parse_workbook(path: Path) -> list[SourceFeatureInput]:
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise RuntimeError("Install the backend dependencies before importing Excel data") from exc

    workbook = load_workbook(path, read_only=True, data_only=True)
    features: list[SourceFeatureInput] = []
    try:
        for sheet in workbook.worksheets:
            rows = sheet.iter_rows(values_only=True)
            header_values: tuple[Any, ...] | None = None
            header_row_number = 0
            buffered_rows: list[tuple[int, tuple[Any, ...]]] = []
            for row_number, row in enumerate(rows, start=1):
                if not any(value not in (None, "") for value in row):
                    continue
                nonempty = sum(value not in (None, "") for value in row)
                if header_values is None:
                    if nonempty < 2:
                        continue
                    header_values = row
                    header_row_number = row_number
                    continue
                buffered_rows.append((row_number, row))

            if header_values is None:
                continue
            headers = [
                str(value).strip() if value not in (None, "") else f"column_{index + 1}"
                for index, value in enumerate(header_values)
            ]
            normalized_headers = [_normalized_header(value) for value in headers]
            for row_number, row in buffered_rows:
                values = {
                    normalized_headers[index]: _json_value(row[index])
                    for index in range(min(len(normalized_headers), len(row)))
                    if normalized_headers[index]
                }
                if not any(value not in (None, "") for value in values.values()):
                    continue
                source_fields = {
                    headers[index]: _json_value(row[index])
                    for index in range(min(len(headers), len(row)))
                    if headers[index]
                }
                geometry = None
                flags: list[str] = []
                start_lat = _get_value(values, "start_latitude", "start_lat", "from_latitude")
                start_lon = _get_value(values, "start_longitude", "start_lon", "from_longitude")
                end_lat = _get_value(values, "end_latitude", "end_lat", "to_latitude")
                end_lon = _get_value(values, "end_longitude", "end_lon", "to_longitude")
                latitude = _get_value(values, "latitude", "lat")
                longitude = _get_value(values, "longitude", "lon", "lng")
                try:
                    if all(value not in (None, "") for value in (start_lat, start_lon, end_lat, end_lon)):
                        geometry = LineString(
                            [
                                (float(start_lon), float(start_lat)),
                                (float(end_lon), float(end_lat)),
                            ]
                        )
                    elif latitude not in (None, "") and longitude not in (None, ""):
                        geometry = Point(float(longitude), float(latitude))
                except (TypeError, ValueError) as exc:
                    flags.append(f"Invalid source coordinates: {exc}")

                sheet_key = _normalized_header(sheet.title)
                if "no_road" in sheet_key or "no_road" in _normalized_header(
                    str(header_values[0] or "")
                ):
                    flags.append("Source flags this habitation as a no-road candidate; field verification required")
                mandal_name = _get_value(values, "mandal")
                gp_name = _get_value(values, "gram_panchayat", "gp")
                habitation_name = _get_value(values, "habitation")
                if "road" in sheet_key:
                    source_name = _get_value(values, "road_name", "name", "habitation")
                elif sheet_key in {"mandal_gp_habitations", "habitations_no_road"}:
                    source_name = _get_value(values, "habitation", "name")
                else:
                    source_name = _get_value(
                        values,
                        "building_name",
                        "asset_name",
                        "name",
                        "habitation",
                        "sheet",
                        "contents",
                    )
                features.append(
                    SourceFeatureInput(
                        source_key=f"{sheet.title}:{row_number}",
                        source_group="workbook",
                        source_layer=sheet.title,
                        source_name=str(source_name).strip() if source_name else None,
                        source_path=f"{sheet.title} / row {row_number}",
                        properties={
                            "source_fields": source_fields,
                            "source_row": row_number,
                            "header_row": header_row_number,
                            "quality_flags": flags,
                        },
                        geometry=geometry,
                        mandal_name=str(mandal_name).strip() if mandal_name else None,
                        gram_panchayat_name=str(gp_name).strip() if gp_name else None,
                        habitation_name=str(habitation_name).strip() if habitation_name else None,
                        needs_field_verification=bool(flags),
                        quality_flags=flags,
                    )
                )
    finally:
        workbook.close()
    return features


def _mandal_lookup(db: Session) -> dict[str, Mandal]:
    result: dict[str, Mandal] = {}
    for mandal in db.scalars(select(Mandal).where(Mandal.deleted_at.is_(None))):
        result[_location_key(mandal.name)] = mandal
        result[_location_key(mandal.code)] = mandal
    return result


def _link_hierarchy(
    db: Session,
    feature: SourceFeatureInput,
    mandals: dict[str, Mandal],
    gps: dict[tuple[str, str], GramPanchayat],
    habitations: dict[tuple[str, str, str], Habitation],
) -> tuple[Mandal | None, GramPanchayat | None, Habitation | None]:
    candidates = [feature.mandal_name]
    if feature.source_path:
        candidates.extend(reversed(feature.source_path.split(" / ")))
    mandal = next(
        (mandals[key] for value in candidates if (key := _location_key(value)) in mandals),
        None,
    )
    if feature.source_group == "workbook" and feature.mandal_name:
        mandal = mandals.get(_location_key(feature.mandal_name), mandal)
    if mandal is None:
        return None, None, None
    gp = gps.get((mandal.id.hex, _location_key(feature.gram_panchayat_name or "")))
    habitation = habitations.get(
        (
            mandal.id.hex,
            _location_key(feature.gram_panchayat_name or ""),
            _location_key(feature.habitation_name or ""),
        )
    )
    if feature.source_group.startswith("atlas_") or feature.source_group == "boundaries":
        names = [_location_key(segment) for segment in (feature.source_path or "").split(" / ")]
        if not gp:
            matching_gps = [
                item
                for (mandal_key, gp_key), item in gps.items()
                if mandal_key == mandal.id.hex and gp_key in names
            ]
            gp = matching_gps[0] if len(matching_gps) == 1 else None
        if not habitation and feature.source_name:
            matching_habitations = [
                item
                for (mandal_key, _, habitation_key), item in habitations.items()
                if mandal_key == mandal.id.hex
                and habitation_key == _location_key(feature.source_name)
            ]
            habitation = matching_habitations[0] if len(matching_habitations) == 1 else None
    return mandal, gp, habitation


def _normalize_feature_geometry(
    feature: SourceFeatureInput,
    district_geometry: BaseGeometry | None,
) -> WKTElement | None:
    geometry = feature.geometry
    if geometry is None:
        return None
    min_x, min_y, max_x, max_y = geometry.bounds
    if not all(math.isfinite(value) for value in (min_x, min_y, max_x, max_y)):
        feature.quality_flags.append("Source coordinates are not finite numbers")
        feature.needs_field_verification = True
        return None
    if min_x < -180 or max_x > 180 or min_y < -90 or max_y > 90:
        feature.quality_flags.append("Coordinates fall outside WGS84 bounds")
        feature.needs_field_verification = True
        return None
    if geometry.is_empty or not geometry.is_valid:
        feature.quality_flags.append("Source geometry is empty or invalid")
        feature.needs_field_verification = True
        return None
    if district_geometry is not None and not geometry.intersects(district_geometry):
        feature.quality_flags.append(
            "Geometry is outside the supplied mandal boundaries; verify source location"
        )
        feature.needs_field_verification = True
    return WKTElement(geometry.wkt, srid=4326)


def _create_reference_hierarchy(
    db: Session,
    workbook_path: Path,
    boundary_features: list[SourceFeatureInput],
) -> tuple[
    dict[str, Mandal],
    dict[tuple[str, str], GramPanchayat],
    dict[tuple[str, str, str], Habitation],
]:
    existing_mandals = _mandal_lookup(db)
    jurisdiction = db.scalars(
        select(Jurisdiction).where(Jurisdiction.code == "itda_paderu")
    ).first()
    if jurisdiction is None:
        jurisdiction = Jurisdiction(
            code="itda_paderu",
            name="ITDA Paderu",
            level="district",
        )
        db.add(jurisdiction)
        db.flush()

    workbook_features = parse_workbook(workbook_path)
    habitation_rows = [
        feature
        for feature in workbook_features
        if feature.source_layer == "Mandal_GP_Habitations"
    ]
    if not habitation_rows:
        raise ValueError("The workbook has no habitation register rows")

    mandals = dict(existing_mandals)
    gps: dict[tuple[str, str], GramPanchayat] = {}
    for item in db.scalars(select(GramPanchayat).where(GramPanchayat.deleted_at.is_(None))):
        parent = db.get(Mandal, item.mandal_id)
        if parent:
            gps[(parent.id.hex, _location_key(item.name))] = item
    habitations: dict[tuple[str, str, str], Habitation] = {}
    for item in db.scalars(select(Habitation).where(Habitation.deleted_at.is_(None))):
        gp = db.get(GramPanchayat, item.gram_panchayat_id)
        parent = db.get(Mandal, gp.mandal_id) if gp else None
        if gp and parent:
            habitations[
                (parent.id.hex, _location_key(gp.name), _location_key(item.name))
            ] = item

    district_mandals: dict[str, Mandal] = {}
    for feature in habitation_rows:
        fields = feature.properties["source_fields"]
        code = str(fields.get("Mandal code") or "").strip()
        name = feature.mandal_name or ""
        mandal = mandals.get(_location_key(name))
        if mandal is None and code:
            normalized_code = re.sub(r"[^a-z0-9]", "", code.lower())
            mandal = mandals.get(normalized_code)
        if mandal is None:
            code_slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
            mandal = Mandal(
                jurisdiction_id=jurisdiction.id,
                code=code_slug,
                name=name,
            )
            db.add(mandal)
            db.flush()
            mandals[_location_key(name)] = mandal
        district_mandals[_location_key(name)] = mandal

        gp_name = feature.gram_panchayat_name or ""
        gp_number = str(fields.get("GP S.No.") or "").strip()
        gp_key = (mandal.id.hex, _location_key(gp_name))
        gp = gps.get(gp_key)
        if gp is None:
            suffix = re.sub(r"\D", "", gp_number) or re.sub(
                r"[^a-z0-9]+", "_", gp_name.lower()
            ).strip("_")
            gp = GramPanchayat(
                mandal_id=mandal.id,
                code=f"{mandal.code}_gp{suffix}",
                name=gp_name,
            )
            db.add(gp)
            db.flush()
            gps[gp_key] = gp

        habitation_name = feature.habitation_name or ""
        habitation_number = str(fields.get("Habitation S.No.") or "").strip()
        habitation_key = (
            mandal.id.hex,
            _location_key(gp_name),
            _location_key(habitation_name),
        )
        habitation = habitations.get(habitation_key)
        if habitation is None:
            suffix = re.sub(r"\D", "", habitation_number) or str(
                feature.properties["source_row"]
            )
            habitation = Habitation(
                gram_panchayat_id=gp.id,
                code=f"{gp.code}_h{suffix}",
                name=habitation_name,
            )
            if (
                feature.geometry is not None
                and feature.geometry.geom_type == "Point"
                and feature.geometry.is_valid
                and all(math.isfinite(value) for value in feature.geometry.bounds)
                and -180 <= feature.geometry.x <= 180
                and -90 <= feature.geometry.y <= 90
            ):
                habitation.geom = WKTElement(feature.geometry.wkt, srid=4326)
            db.add(habitation)
            db.flush()
            habitations[habitation_key] = habitation

    for feature in boundary_features:
        if feature.source_layer != "ASR_Mandal_Boundaries" or not feature.geometry:
            continue
        mandal = mandals.get(_location_key(feature.source_name))
        if mandal is None:
            continue
        geometry = feature.geometry
        if geometry.geom_type == "Polygon":
            from shapely.geometry import MultiPolygon

            geometry = MultiPolygon([geometry])
        elif geometry.geom_type == "GeometryCollection":
            from shapely.geometry import MultiPolygon

            polygons = [item for item in geometry.geoms if item.geom_type == "Polygon"]
            if polygons:
                geometry = MultiPolygon(polygons)
        if geometry.geom_type == "MultiPolygon":
            mandal.geom = WKTElement(geometry.wkt, srid=4326)

    db.flush()
    return mandals, gps, habitations


def _import_file(
    db: Session,
    *,
    path: Path,
    source_group: str,
    features: list[SourceFeatureInput],
    mandals: dict[str, Mandal],
    gps: dict[tuple[str, str], GramPanchayat],
    habitations: dict[tuple[str, str, str], Habitation],
    district_geometry: BaseGeometry | None,
) -> dict[str, int]:
    content_hash = sha256(path.read_bytes()).hexdigest()
    existing_import = db.scalars(
        select(ImportRecord.id).where(
            ImportRecord.source_sha256 == content_hash,
            ImportRecord.target_entity == "official_source_features",
            ImportRecord.status == "completed",
        )
    ).first()
    if existing_import is not None:
        return {"skipped": 1, "total": len(features), "imported": 0, "verification": 0}

    import_record = ImportRecord(
        source_filename=path.name,
        source_format=path.suffix.lstrip(".").lower(),
        target_entity="official_source_features",
        status="pending",
        source_sha256=content_hash,
    )
    db.add(import_record)
    db.flush()
    existing_keys = set(
        db.scalars(
            select(OfficialSourceFeature.source_key).where(
                OfficialSourceFeature.source_sha256 == content_hash
            )
        )
    )
    count = 0
    verification = 0
    for feature in features:
        if feature.source_key in existing_keys:
            continue
        mandal, gp, habitation = _link_hierarchy(db, feature, mandals, gps, habitations)
        geometry = _normalize_feature_geometry(feature, district_geometry)
        properties = dict(feature.properties)
        if mandal:
            properties["source_mandal"] = mandal.name
        if gp:
            properties["source_gram_panchayat"] = gp.name
        if habitation:
            properties["source_habitation"] = habitation.name
        if feature.quality_flags:
            properties["quality_flags"] = list(dict.fromkeys(feature.quality_flags))
        db.add(
            OfficialSourceFeature(
                source_filename=path.name,
                source_sha256=content_hash,
                source_key=feature.source_key,
                source_group=source_group,
                source_layer=feature.source_layer,
                source_name=feature.source_name,
                source_path=feature.source_path,
                mandal_id=mandal.id if mandal else None,
                gram_panchayat_id=gp.id if gp else None,
                habitation_id=habitation.id if habitation else None,
                needs_field_verification=feature.needs_field_verification,
                geom=geometry,
                properties=properties,
            )
        )
        count += 1
        verification += int(feature.needs_field_verification)
        if count % 500 == 0:
            db.flush()

    import_record.rows_total = len(features)
    import_record.rows_imported = count
    import_record.rows_rejected = 0
    import_record.status = "completed"
    import_record.errors = []
    import_record.summary = {
        "source_group": source_group,
        "needs_field_verification": verification,
    }
    db.commit()
    return {"skipped": 0, "total": len(features), "imported": count, "verification": verification}


def import_official_sources(db: Session, source_dir: Path) -> dict[str, dict[str, int]]:
    missing = [name for name, _ in DEFAULT_SOURCE_FILES if not (source_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing official source file(s): {', '.join(missing)}")

    boundary_path = source_dir / "ASR_Mandal_Boundaries.kml"
    boundary_features = parse_kml(
        boundary_path.read_bytes(),
        filename=boundary_path.name,
        source_group="boundaries",
    )
    workbook_path = source_dir / "ASR_Mandal_GP_Habitation_Assets_Roads.xlsx"
    mandals, gps, habitations = _create_reference_hierarchy(
        db,
        workbook_path,
        boundary_features,
    )
    boundary_geometries = [
        feature.geometry
        for feature in boundary_features
        if feature.geometry is not None and feature.geometry.is_valid
    ]
    district_geometry = unary_union(boundary_geometries) if boundary_geometries else None

    results: dict[str, dict[str, int]] = {}
    for filename, source_group in DEFAULT_SOURCE_FILES:
        path = source_dir / filename
        if path.suffix.lower() == ".kml":
            features = (
                boundary_features
                if path == boundary_path
                else parse_kml(
                    path.read_bytes(),
                    filename=path.name,
                    source_group=source_group,
                )
            )
        else:
            features = parse_workbook(path)
        try:
            results[filename] = _import_file(
                db,
                path=path,
                source_group=source_group,
                features=features,
                mandals=mandals,
                gps=gps,
                habitations=habitations,
                district_geometry=district_geometry,
            )
        except Exception:
            db.rollback()
            raise
    return results
