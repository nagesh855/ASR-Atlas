from shapely.geometry import LineString, Point, Polygon

from app.services.gis_import import _load_file, _validate_geometry


def test_geometry_validation() -> None:
    valid, error = _validate_geometry(Point(82.0, 18.0))
    assert valid
    assert error is None
    valid, error = _validate_geometry(Point(181.0, 18.0))
    assert not valid
    assert "outside" in error


def test_geojson_load() -> None:
    content = b'''{"type":"FeatureCollection","features":[{"type":"Feature","properties":{"name":"A","code":"A"},"geometry":{"type":"Point","coordinates":[82.0,18.0]}}]}'''
    frame = _load_file(content, "test.geojson")
    assert len(frame) == 1
    assert frame.iloc[0].geometry.geom_type == "Point"


def test_excel_load() -> None:
    import io
    import pandas as pd
    buffer = io.BytesIO()
    pd.DataFrame(
        [{"name": "A", "code": "A", "longitude": 82.0, "latitude": 18.0}]
    ).to_excel(buffer, index=False)
    frame = _load_file(buffer.getvalue(), "test.xlsx")
    assert len(frame) == 1
    assert frame.iloc[0].geometry.geom_type == "Point"


def test_kml_fallback_load() -> None:
    content = b'''<kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark><name>A</name><Point><coordinates>82.0,18.0,0</coordinates></Point></Placemark></Document></kml>'''
    frame = _load_file(content, "test.kml")
    assert len(frame) == 1
    assert frame.iloc[0].geometry.geom_type == "Point"
