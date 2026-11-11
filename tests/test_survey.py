"""Tests for camera footprint and survey spacing."""

import pytest

from mission_planning.survey import camera_footprint, survey_spacing


def test_footprint_at_90_degrees_is_twice_the_height():
    footprint = camera_footprint(30, 90, 90)
    assert footprint["width_m"] == pytest.approx(60.0)


def test_higher_flight_gives_wider_footprint():
    low = camera_footprint(20, 70, 55)["width_m"]
    high = camera_footprint(40, 70, 55)["width_m"]
    assert high == pytest.approx(2 * low)


def test_line_and_photo_spacing():
    result = survey_spacing(30, 70, 55, side_overlap=0.6, forward_overlap=0.7)
    assert result["line_spacing_m"] == pytest.approx(16.80, abs=0.01)
    assert result["photo_spacing_m"] == pytest.approx(9.37, abs=0.01)


def test_zero_overlap_spacing_equals_footprint():
    result = survey_spacing(30, 70, 55, side_overlap=0.0, forward_overlap=0.0)
    assert result["line_spacing_m"] == pytest.approx(result["footprint_width_m"])


def test_full_overlap_is_rejected():
    with pytest.raises(ValueError):
        survey_spacing(30, 70, 55, side_overlap=1.0, forward_overlap=0.7)


def test_zero_height_is_rejected():
    with pytest.raises(ValueError):
        camera_footprint(0, 70, 55)


def test_impossible_field_of_view_is_rejected():
    with pytest.raises(ValueError):
        camera_footprint(30, 180, 55)
