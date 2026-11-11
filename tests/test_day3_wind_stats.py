"""Tests for the Day 3 wind statistics."""

import pytest

from app.day3_wind_stats import summarise_wind


def test_summary_values_are_correct():
    result = summarise_wind([3.2, 4.1, 5.0, 6.8, 7.5, 9.1, 8.4, 5.9])
    assert result["average"] == pytest.approx(6.25)
    assert result["maximum"] == 9.1
    assert result["minimum"] == 3.2
    assert result["above_limit"] == 2


def test_reading_exactly_at_limit_is_not_above_it():
    # Boundary case: 8.0 is not MORE than 8.0.
    assert summarise_wind([8.0, 5.0])["above_limit"] == 0


def test_empty_list_is_rejected():
    with pytest.raises(ValueError):
        summarise_wind([])


def test_negative_wind_is_rejected():
    with pytest.raises(ValueError):
        summarise_wind([3.0, -1.0])
