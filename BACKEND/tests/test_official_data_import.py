from pathlib import Path

from openpyxl import Workbook
from shapely.geometry import LineString, MultiPolygon, Point, box

from app.services.official_data_import import (
    SourceFeatureInput,
    _normalize_feature_geometry,
    parse_kml,
    parse_workbook,
)


def test_kml_parser_preserves_nested_names_and_multi_geometry() -> None:
    content = b"""<kml xmlns="http://www.opengis.net/kml/2.2"><Document>
    <Folder><name>Ananthagiri Mandal</name><Placemark>
    <name>Boundary sample</name><description>source notes</description>
    <MultiGeometry><Polygon><outerBoundaryIs><LinearRing><coordinates>
    82,18,0 83,18,0 83,19,0 82,18,0
    </coordinates></LinearRing></outerBoundaryIs></Polygon>
    <Polygon><outerBoundaryIs><LinearRing><coordinates>
    82,18,0 82.5,18,0 82.5,18.5,0 82,18,0
    </coordinates></LinearRing></outerBoundaryIs></Polygon></MultiGeometry>
    </Placemark></Folder></Document></kml>"""

    records = parse_kml(content, filename="sample.kml", source_group="boundaries")

    assert len(records) == 1
    record = records[0]
    assert record.source_name == "Boundary sample"
    assert record.source_path == "Ananthagiri Mandal"
    assert record.mandal_name == "Ananthagiri Mandal"
    assert isinstance(record.geometry, MultiPolygon)
    assert record.properties["description"] == "source notes"


def test_kml_parser_retains_point_and_line_geometries() -> None:
    content = b"""<kml xmlns="http://www.opengis.net/kml/2.2"><Document>
    <Placemark><name>A</name><Point><coordinates>82.1,18.2,0</coordinates></Point></Placemark>
    <Placemark><name>B</name><LineString><coordinates>82,18 82.1,18.1</coordinates></LineString></Placemark>
    </Document></kml>"""

    records = parse_kml(content, filename="sample.kml", source_group="atlas_original")

    assert isinstance(records[0].geometry, Point)
    assert isinstance(records[1].geometry, LineString)


def test_workbook_parser_keeps_source_fields_and_marks_no_road_rows(tmp_path: Path) -> None:
    path = tmp_path / "source.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Habitations_No_Road"
    sheet.append(["To be field verified"])
    sheet.append([])
    sheet.append(["Mandal", "Gram Panchayat", "Habitation", "Latitude", "Longitude"])
    sheet.append(["Ananthagiri", "Borra", "Konda", 18.2, 82.9])
    workbook.save(path)
    workbook.close()

    records = parse_workbook(path)

    assert len(records) == 1
    record = records[0]
    assert record.source_name == "Konda"
    assert record.mandal_name == "Ananthagiri"
    assert record.gram_panchayat_name == "Borra"
    assert record.habitation_name == "Konda"
    assert isinstance(record.geometry, Point)
    assert record.needs_field_verification
    assert record.properties["source_fields"]["Latitude"] == 18.2


def test_out_of_district_geometry_is_retained_and_flagged_for_verification() -> None:
    feature = SourceFeatureInput(
        source_key="placemark:1",
        source_group="atlas_alternate",
        source_layer="atlas",
        source_name="Outside boundary sample",
        source_path=None,
        properties={},
        geometry=Point(84.5, 18.5),
    )

    geometry = _normalize_feature_geometry(feature, box(80, 14, 84, 20))

    assert geometry is not None
    assert feature.needs_field_verification
    assert any("outside the supplied mandal boundaries" in flag for flag in feature.quality_flags)
