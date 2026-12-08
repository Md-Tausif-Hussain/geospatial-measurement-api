
import pytest

from shapely.geometry import (
    Polygon,
    LineString,
    Point,
    GeometryCollection,
    mapping
)

from app.services.measurement import calculate_measurements


SOURCE_CRS = "EPSG:4326"


def create_feature(geometry):
    """Create a GeoJSON feature for testing."""

    return {
        "type": "Feature",
        "properties": {"name": "test_feature"},
        "geometry": mapping(geometry)
    }


def test_polygon_area_calculation():
    """Polygon should return a positive area in square metres."""

    polygon = Polygon([
        (88.36, 22.57),
        (88.361, 22.57),
        (88.361, 22.571),
        (88.36, 22.571),
        (88.36, 22.57)
    ])

    result = calculate_measurements(
        [create_feature(polygon)],
        SOURCE_CRS
    )

    measurement = result["measurements"][0]

    assert measurement["geometry_type"] == "Polygon"
    assert measurement["measurement_type"] == "area"
    assert measurement["measurement_status"] == "COMPLETED"
    assert measurement["area_sqm"] > 0
    assert result["measurement_crs"] == "EPSG:32645"


def test_linestring_length_calculation():
    """LineString should return a positive length in metres."""

    line = LineString([
        (88.36, 22.57),
        (88.361, 22.571)
    ])

    result = calculate_measurements(
        [create_feature(line)],
        SOURCE_CRS
    )

    measurement = result["measurements"][0]

    assert measurement["geometry_type"] == "LineString"
    assert measurement["measurement_type"] == "length"
    assert measurement["measurement_status"] == "COMPLETED"
    assert measurement["length_m"] > 0


def test_point_requires_no_measurement():
    """Point geometry should not require area or length."""

    point = Point(88.36, 22.57)

    result = calculate_measurements(
        [create_feature(point)],
        SOURCE_CRS
    )

    measurement = result["measurements"][0]

    assert measurement["geometry_type"] == "Point"
    assert measurement["measurement_status"] == "NOT_REQUIRED"
    assert measurement["measurement_type"] == "none"


def test_unsupported_geometry_handling():
    """Unsupported geometry should not crash the application."""

    geometry = GeometryCollection([
        Point(88.36, 22.57),
        LineString([
            (88.36, 22.57),
            (88.361, 22.571)
        ])
    ])

    result = calculate_measurements(
        [create_feature(geometry)],
        SOURCE_CRS
    )

    measurement = result["measurements"][0]

    assert measurement["geometry_type"] == "GeometryCollection"
    assert measurement["measurement_status"] == "UNSUPPORTED"
    assert "reason" in measurement


def test_missing_crs_handling():
    """Missing CRS should produce unavailable measurements."""

    polygon = Polygon([
        (88.36, 22.57),
        (88.361, 22.57),
        (88.361, 22.571),
        (88.36, 22.571),
        (88.36, 22.57)
    ])

    result = calculate_measurements(
        [create_feature(polygon)],
        None
    )

    measurement = result["measurements"][0]

    assert result["measurement_crs"] is None
    assert measurement["measurement_status"] == "UNAVAILABLE"
    assert measurement["reason"] == "Source CRS is missing."


def test_empty_feature_list():
    """An empty feature list should return an empty result."""

    result = calculate_measurements([], SOURCE_CRS)

    assert result["measurements"] == []
    assert result["measurement_crs"] is None


def test_empty_geometry_handling():
    """Empty geometry should be handled gracefully."""

    feature = {
        "type": "Feature",
        "properties": {},
        "geometry": None
    }

    result = calculate_measurements(
        [feature],
        SOURCE_CRS
    )

    measurement = result["measurements"][0]

    assert measurement["measurement_status"] == "UNSUPPORTED"


def test_multipolygon_area_calculation():
    """MultiPolygon should also support area calculation."""

    polygon1 = Polygon([
        (88.36, 22.57),
        (88.361, 22.57),
        (88.361, 22.571),
        (88.36, 22.571)
    ])

    polygon2 = Polygon([
        (88.362, 22.57),
        (88.363, 22.57),
        (88.363, 22.571),
        (88.362, 22.571)
    ])

    from shapely.geometry import MultiPolygon

    geometry = MultiPolygon([polygon1, polygon2])

    result = calculate_measurements(
        [create_feature(geometry)],
        SOURCE_CRS
    )

    measurement = result["measurements"][0]

    assert measurement["geometry_type"] == "MultiPolygon"
    assert measurement["measurement_type"] == "area"
    assert measurement["area_sqm"] > 0
