import math

import pytest

from dashboard.geo import (
    bounding_box_span_m,
    latlon_to_local_xy,
    local_xy_to_latlon,
    polygon_centroid_latlon,
    polygon_latlon_to_local,
)


HOME_LAT, HOME_LON = 52.5200, 13.4050


def test_home_point_converts_to_origin():
    x, y = latlon_to_local_xy(HOME_LAT, HOME_LON, HOME_LAT, HOME_LON)
    assert x == pytest.approx(0.0, abs=1e-9)
    assert y == pytest.approx(0.0, abs=1e-9)


def test_point_north_of_home_has_positive_y_zero_x():
    # Roughly 111 m per 0.001 degree of latitude.
    x, y = latlon_to_local_xy(HOME_LAT + 0.001, HOME_LON, HOME_LAT, HOME_LON)
    assert x == pytest.approx(0.0, abs=1e-6)
    assert y > 0
    assert y == pytest.approx(111.0, rel=0.05)


def test_point_east_of_home_has_positive_x_zero_y():
    x, y = latlon_to_local_xy(HOME_LAT, HOME_LON + 0.001, HOME_LAT, HOME_LON)
    assert y == pytest.approx(0.0, abs=1e-6)
    assert x > 0


def test_point_south_west_of_home_has_negative_x_and_y():
    x, y = latlon_to_local_xy(HOME_LAT - 0.001, HOME_LON - 0.001, HOME_LAT, HOME_LON)
    assert x < 0
    assert y < 0


def test_round_trip_conversion_matches_original_point():
    lat, lon = 52.5231, 13.4102
    x, y = latlon_to_local_xy(lat, lon, HOME_LAT, HOME_LON)
    back_lat, back_lon = local_xy_to_latlon(x, y, HOME_LAT, HOME_LON)
    assert back_lat == pytest.approx(lat, abs=1e-9)
    assert back_lon == pytest.approx(lon, abs=1e-9)


def test_polygon_conversion_preserves_point_order_and_count():
    points = [
        (52.5200, 13.4050),
        (52.5205, 13.4060),
        (52.5210, 13.4050),
    ]
    result = polygon_latlon_to_local(points, HOME_LAT, HOME_LON)
    assert len(result) == 3
    assert result[0] == pytest.approx((0.0, 0.0), abs=1e-6)
    # second point should be further north and east than the first
    assert result[1][0] > result[0][0]
    assert result[1][1] > result[0][1]


def test_local_xy_to_latlon_is_true_inverse_of_latlon_to_local_xy():
    for x_m, y_m in [(0, 0), (100, 50), (-200, 300), (1000, -1000)]:
        lat, lon = local_xy_to_latlon(x_m, y_m, HOME_LAT, HOME_LON)
        back_x, back_y = latlon_to_local_xy(lat, lon, HOME_LAT, HOME_LON)
        assert back_x == pytest.approx(x_m, abs=1e-6)
        assert back_y == pytest.approx(y_m, abs=1e-6)


def test_polygon_centroid_is_average_of_corners():
    points = [(52.0, 13.0), (52.0, 13.0), (52.0, 13.0)]
    lat, lon = polygon_centroid_latlon(points)
    assert lat == pytest.approx(52.0)
    assert lon == pytest.approx(13.0)


def test_polygon_centroid_averages_distinct_points():
    points = [(10.0, 20.0), (20.0, 20.0)]
    lat, lon = polygon_centroid_latlon(points)
    assert lat == pytest.approx(15.0)
    assert lon == pytest.approx(20.0)


def test_polygon_centroid_raises_on_empty_list():
    with pytest.raises(ValueError):
        polygon_centroid_latlon([])


def test_bounding_box_span_of_a_simple_rectangle():
    points = [(0, 0), (100, 0), (100, 50), (0, 50)]
    width_m, height_m = bounding_box_span_m(points)
    assert width_m == pytest.approx(100.0)
    assert height_m == pytest.approx(50.0)


def test_bounding_box_span_handles_negative_coordinates():
    points = [(-50, -20), (50, 30)]
    width_m, height_m = bounding_box_span_m(points)
    assert width_m == pytest.approx(100.0)
    assert height_m == pytest.approx(50.0)


def test_bounding_box_span_raises_on_empty_list():
    with pytest.raises(ValueError):
        bounding_box_span_m([])
