"""Tests for the rectangular inspection area."""

import pytest

from mission_planning.area import rectangle_area


def test_area_is_width_times_height():
    assert rectangle_area(120, 80)["area_m2"] == 9600.0


def test_corners_are_correct():
    corners = rectangle_area(100, 50)["corners"]
    assert corners == [(0.0, 0.0), (100.0, 0.0), (100.0, 50.0), (0.0, 50.0)]


def test_zero_or_negative_size_is_rejected():
    with pytest.raises(ValueError):
        rectangle_area(0, 50)
    with pytest.raises(ValueError):
        rectangle_area(100, -5)


def test_too_large_area_is_rejected():
    with pytest.raises(ValueError):
        rectangle_area(501, 100)
