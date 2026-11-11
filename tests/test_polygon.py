"""Tests for the polygon tools."""

import pytest

from mission_planning.area import rectangle_area
from mission_planning.polygon import point_in_polygon, polygon_area, polygon_summary

LAND = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]


def test_rectangle_area():
    assert polygon_area([(0, 0), (100, 0), (100, 50), (0, 50)]) == 5000.0


def test_irregular_land_area():
    assert polygon_area(LAND) == 11300.0


def test_area_is_the_same_in_either_direction():
    assert polygon_area(list(reversed(LAND))) == 11300.0


def test_perimeter():
    assert polygon_summary(LAND)["perimeter_m"] == pytest.approx(416.67, abs=0.01)


def test_bounding_box():
    box = polygon_summary(LAND)["bounding_box"]
    assert box == {"min_x": 0.0, "max_x": 140.0, "min_y": 0.0, "max_y": 100.0}


def test_points_inside_and_outside():
    assert point_in_polygon((60, 40), LAND) is True
    assert point_in_polygon((130, 90), LAND) is False
    assert point_in_polygon((-5, 40), LAND) is False


def test_too_few_corners_rejected():
    with pytest.raises(ValueError):
        polygon_summary([(0, 0), (10, 0)])


def test_corners_on_one_line_rejected():
    with pytest.raises(ValueError):
        polygon_summary([(0, 0), (1, 1), (2, 2)])


def test_matches_rectangle_from_step_a():
    rect = rectangle_area(120, 80)
    assert polygon_summary(rect["corners"])["area_m2"] == rect["area_m2"]
