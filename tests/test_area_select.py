from dashboard.area_select import extract_polygon_points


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
