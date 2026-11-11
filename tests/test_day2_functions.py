"""Tests for the Day 2 fixed-threshold battery rule."""

import pytest

from app.day2_functions import decide_fixed_threshold


def test_high_battery_continues():
    assert decide_fixed_threshold(80) == "CONTINUE MISSION"


def test_medium_battery_warns():
    assert decide_fixed_threshold(40) == "CONTINUE MISSION, BUT WATCH THE BATTERY"


def test_low_battery_returns_home():
    assert decide_fixed_threshold(20) == "RETURN HOME"


def test_exactly_at_return_threshold_returns_home():
    # Boundary case: 30% must already trigger RETURN HOME.
    assert decide_fixed_threshold(30) == "RETURN HOME"


def test_impossible_battery_value_is_rejected():
    with pytest.raises(ValueError):
        decide_fixed_threshold(250)
