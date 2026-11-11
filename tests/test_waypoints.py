"""Tests for the survey route generator."""

import pytest

from mission_planning.polygon import point_in_polygon
from mission_planning.waypoints import build_waypoints, route_summary, survey_lines

RECTANGLE = [(0, 0), (100, 0), (100, 50), (0, 50)]
LAND = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]
U_SHAPE = [(0, 0), (100, 0), (100, 100), (70, 100), (70, 30), (30, 30), (30, 100), (0, 100)]


def test_rectangle_has_five_lines_of_full_width():
    lines = survey_lines(RECTANGLE, 10)
    assert len(lines) == 5
    for y, x_start, x_end in lines:
        assert x_start == pytest.approx(0.0)
        assert x_end == pytest.approx(100.0)


def test_route_starts_at_home_and_returns_home():
    waypoints = build_waypoints(RECTANGLE, 10)
    assert waypoints[0]["type"] == "HOME"
    assert waypoints[-1]["type"] == "RETURN"
    assert (waypoints[-1]["x"], waypoints[-1]["y"]) == (0.0, 0.0)


def test_lines_alternate_direction():
    waypoints = build_waypoints(RECTANGLE, 10)
    # first line goes west to east, second line east to west
    assert waypoints[1]["x"] < waypoints[2]["x"]
    assert waypoints[3]["x"] > waypoints[4]["x"]


def test_rectangle_route_distances():
    summary = route_summary(build_waypoints(RECTANGLE, 10))
    assert summary["survey_distance_m"] == pytest.approx(500.0)
    assert summary["total_distance_m"] == pytest.approx(654.66, abs=0.01)


def test_every_survey_point_is_on_or_inside_the_land():
    # Points sit on the boundary, so nudge each one slightly towards the land's centre.
    for wp in build_waypoints(LAND, 16.8):
        if wp["type"] == "SURVEY":
            nudged = (wp["x"] + (70 - wp["x"]) * 0.001, wp["y"] + (40 - wp["y"]) * 0.001)
            assert point_in_polygon(nudged, LAND)


def test_headings_east_and_north():
    legs = route_summary(build_waypoints(RECTANGLE, 10))["legs"]
    assert legs[0]["heading_deg"] == pytest.approx(0.0)    # home to first line: north
    assert legs[1]["heading_deg"] == pytest.approx(90.0)   # first line: east


def test_concave_shape_is_refused():
    with pytest.raises(ValueError):
        build_waypoints(U_SHAPE, 10)


def test_area_too_small_is_refused():
    with pytest.raises(ValueError):
        build_waypoints([(0, 0), (10, 0), (10, 5), (0, 5)], 50)


def test_zero_spacing_is_refused():
    with pytest.raises(ValueError):
        build_waypoints(RECTANGLE, 0)
