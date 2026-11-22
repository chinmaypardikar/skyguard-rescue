import pytest

from dashboard.area_select import extract_polygon_points, normalize_longitude


def test_extract_polygon_points_returns_none_when_nothing_drawn():
    assert extract_polygon_points({}) is None
    assert extract_polygon_points(None) is None
    assert extract_polygon_points({"last_active_drawing": None}) is None


def test_extract_polygon_points_returns_none_for_non_polygon_shape():
    map_output = {
        "last_active_drawing": {"geometry": {"type": "Point", "coordinates": [13.4, 52.5]}},
    }
    assert extract_polygon_points(map_output) is None


def test_extract_polygon_points_parses_a_drawn_polygon():
    # GeoJSON order is [lon, lat]; ring closes by repeating the first point.
    map_output = {
        "last_active_drawing": {
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [13.4050, 52.5200],
                    [13.4060, 52.5200],
                    [13.4060, 52.5210],
                    [13.4050, 52.5200],  # closing duplicate
                ]],
            }
        }
    }
    result = extract_polygon_points(map_output)
    assert result == [
        (52.5200, 13.4050),
        (52.5200, 13.4060),
        (52.5210, 13.4060),
    ]


def test_extract_polygon_points_handles_rectangle_drawn_as_polygon():
    map_output = {
        "last_active_drawing": {
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [13.4050, 52.5200],
                    [13.4070, 52.5200],
                    [13.4070, 52.5220],
                    [13.4050, 52.5220],
                    [13.4050, 52.5200],
                ]],
            }
        }
    }
    result = extract_polygon_points(map_output)
    assert len(result) == 4
    assert result[0] == (52.5200, 13.4050)


def test_extract_polygon_points_returns_none_when_fewer_than_three_points():
    map_output = {
        "last_active_drawing": {
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [13.4050, 52.5200],
                    [13.4060, 52.5200],
                ]],
            }
        }
    }
    assert extract_polygon_points(map_output) is None


def test_normalize_longitude_leaves_valid_values_unchanged():
    assert normalize_longitude(73.76) == pytest.approx(73.76)
    assert normalize_longitude(-73.76) == pytest.approx(-73.76)
    assert normalize_longitude(0.0) == pytest.approx(0.0)


def test_normalize_longitude_unwraps_a_value_past_360():
    # Leaflet can return "unwrapped" longitudes after panning a long way
    # sideways: 433.76 and 73.76 are the same real place.
    assert normalize_longitude(433.76171778571427) == pytest.approx(73.76171778571427)


def test_normalize_longitude_unwraps_a_negative_out_of_range_value():
    assert normalize_longitude(-250.0) == pytest.approx(110.0)


def test_extract_polygon_points_normalizes_unwrapped_longitudes():
    map_output = {
        "last_active_drawing": {
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [433.76, 52.5200],
                    [433.78, 52.5200],
                    [433.78, 52.5210],
                    [433.76, 52.5200],  # closing duplicate
                ]],
            }
        }
    }
    result = extract_polygon_points(map_output)
    assert all(-180 <= lon <= 180 for lat, lon in result)
    assert result[0] == pytest.approx((52.5200, 73.76))
