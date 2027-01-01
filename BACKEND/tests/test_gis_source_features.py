from types import SimpleNamespace
from uuid import uuid4

from geoalchemy2.shape import from_shape
from shapely.geometry import GeometryCollection, LineString, Point

from app.services.gis import _model_to_feature


def test_geometry_collection_is_serialized_as_valid_geojson() -> None:
    source_geometry = GeometryCollection(
        [Point(82.1, 18.2), LineString([(82.0, 18.0), (82.1, 18.1)])]
    )
    source_record = SimpleNamespace(
        id=uuid4(),
        geom=from_shape(source_geometry, srid=4326),
        properties={"source_layer": "mixed"},
    )

    feature = _model_to_feature(source_record, "source_records")

    assert feature["geometry"] == source_geometry.__geo_interface__
