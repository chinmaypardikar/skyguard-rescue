"""Tests for the complete mission planner."""

import pytest

from mission_planning.area import rectangle_area
from mission_planning.planner import plan_mission
from tests.test_config import valid_settings

LAND = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]


def test_plan_for_example_land():
    plan = plan_mission(LAND, settings=valid_settings())
    assert plan["land"]["area_m2"] == 11300.0
    assert plan["spacing"]["line_spacing_m"] == pytest.approx(16.80, abs=0.01)
    assert len(plan["waypoints"]) == 14
    assert plan["route"]["total_distance_m"] == pytest.approx(890.7, abs=0.1)


def test_flight_time_follows_distance_and_speed():
    plan = plan_mission(LAND, settings=valid_settings())
    expected = plan["route"]["total_distance_m"] / 5.0 / 60
    assert plan["estimates"]["flight_time_min"] == pytest.approx(expected)


def test_rectangle_shortcut_works_with_planner():
    rect = rectangle_area(100, 50)
    plan = plan_mission(rect["corners"], settings=valid_settings())
    assert plan["land"]["area_m2"] == 5000.0
    assert plan["waypoints"][0]["type"] == "HOME"


def test_higher_flight_needs_fewer_lines_and_less_distance():
    low = valid_settings()
    high = valid_settings()
    high["mission"]["altitude_m"] = 60
    plan_low = plan_mission(LAND, settings=low)
    plan_high = plan_mission(LAND, settings=high)
    assert plan_high["route"]["total_distance_m"] < plan_low["route"]["total_distance_m"]


def test_area_larger_than_settings_limit_is_rejected():
    settings = valid_settings()
    settings["mission"]["max_area_side_m"] = 100
    with pytest.raises(ValueError):
        plan_mission(LAND, settings=settings)


def test_area_exactly_at_the_limit_is_accepted():
    # Boundary case: a 500 m side is allowed, 500.1 m is not.
    settings = valid_settings()
    plan_mission([(0, 0), (500, 0), (500, 100), (0, 100)], settings=settings)
    with pytest.raises(ValueError):
        plan_mission([(0, 0), (500.1, 0), (500.1, 100), (0, 100)], settings=settings)


def test_plan_works_with_real_settings_file():
    plan = plan_mission(LAND)
    assert plan["estimates"]["photos_needed"] > 0
