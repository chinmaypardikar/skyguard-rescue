"""Tests for the Day 2 status-based decision function."""

import pytest

from app.day2_status import decide_with_status


def test_low_spare_energy_returns_home():
    status = {"battery_percent": 45, "return_energy_percent": 40, "gps_quality": "good"}
    assert decide_with_status(status)["decision"] == "RETURN HOME"


def test_healthy_flight_continues():
    status = {"battery_percent": 70, "return_energy_percent": 20, "gps_quality": "good"}
    assert decide_with_status(status)["decision"] == "CONTINUE MISSION"


def test_poor_gps_requests_human():
    status = {"battery_percent": 80, "return_energy_percent": 20, "gps_quality": "poor"}
    assert decide_with_status(status)["decision"] == "REQUEST HUMAN INTERVENTION"


def test_energy_rule_beats_gps_rule():
    # Both problems at once: the mandatory energy rule must win.
    status = {"battery_percent": 45, "return_energy_percent": 40, "gps_quality": "poor"}
    assert decide_with_status(status)["decision"] == "RETURN HOME"


def test_missing_value_is_rejected():
    with pytest.raises(ValueError):
        decide_with_status({"battery_percent": 50})
