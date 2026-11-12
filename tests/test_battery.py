"""Tests for the battery maths."""

import pytest

from energy_prediction.battery import (
    energy_from_log,
    energy_to_percent,
    energy_used_wh,
    reserve_energy_wh,
    total_energy_wh,
    usable_energy_wh,
)
from tests.test_config import valid_settings


def battery():
    return valid_settings()["battery"]


def test_total_energy_of_a_4s_5000_mah_battery():
    assert total_energy_wh(5000, 4, 3.7) == pytest.approx(74.0)


def test_usable_energy_uses_the_health_factor():
    assert usable_energy_wh(battery()) == pytest.approx(66.6)


def test_health_factor_of_exactly_one_is_allowed():
    settings = battery()
    settings["health_factor"] = 1.0
    assert usable_energy_wh(settings) == pytest.approx(74.0)


def test_reserve_is_a_percentage_of_usable_energy():
    assert reserve_energy_wh(battery()) == pytest.approx(6.66)


def test_energy_to_percent():
    assert energy_to_percent(6.66, battery()) == pytest.approx(10.0)


def test_energy_used_from_voltage_current_time():
    assert energy_used_wh(14.8, 11.0, 60) == pytest.approx(2.7133, abs=0.0001)
    assert energy_used_wh(10, 1, 3600) == pytest.approx(10.0)     # 10 W for one hour = 10 Wh


def test_constant_log_matches_the_simple_formula():
    log = [
        {"time_s": 0, "voltage_v": 14.8, "current_a": 10.0},
        {"time_s": 60, "voltage_v": 14.8, "current_a": 10.0},
    ]
    assert energy_from_log(log) == pytest.approx(energy_used_wh(14.8, 10.0, 60))


def test_log_with_changing_values_uses_the_trapezoid_rule():
    log = [
        {"time_s": 0, "voltage_v": 16.2, "current_a": 12.0},
        {"time_s": 10, "voltage_v": 15.9, "current_a": 11.0},
        {"time_s": 20, "voltage_v": 15.8, "current_a": 11.0},
        {"time_s": 30, "voltage_v": 15.7, "current_a": 10.5},
        {"time_s": 40, "voltage_v": 15.6, "current_a": 10.5},
    ]
    assert energy_from_log(log) == pytest.approx(1.92403, abs=0.0001)


def test_impossible_battery_values_are_rejected():
    with pytest.raises(ValueError):
        total_energy_wh(0, 4, 3.7)
    with pytest.raises(ValueError):
        total_energy_wh(5000, 0, 3.7)
    with pytest.raises(ValueError):
        total_energy_wh(5000, 2.5, 3.7)
    with pytest.raises(ValueError):
        total_energy_wh(5000, 4, 0)


def test_impossible_health_factor_is_rejected():
    for bad in [0, -0.5, 1.2]:
        settings = battery()
        settings["health_factor"] = bad
        with pytest.raises(ValueError):
            usable_energy_wh(settings)


def test_reserve_of_100_percent_is_rejected():
    settings = battery()
    settings["reserve_percent"] = 100
    with pytest.raises(ValueError):
        reserve_energy_wh(settings)


def test_negative_values_are_rejected():
    with pytest.raises(ValueError):
        energy_used_wh(14.8, -1, 60)
    with pytest.raises(ValueError):
        energy_used_wh(14.8, 10, -5)


def test_log_with_one_sample_is_rejected():
    with pytest.raises(ValueError):
        energy_from_log([{"time_s": 0, "voltage_v": 14.8, "current_a": 10}])


def test_log_with_non_increasing_time_is_rejected():
    log = [
        {"time_s": 10, "voltage_v": 14.8, "current_a": 10},
        {"time_s": 10, "voltage_v": 14.8, "current_a": 10},
    ]
    with pytest.raises(ValueError):
        energy_from_log(log)


def test_log_with_negative_current_is_rejected():
    log = [
        {"time_s": 0, "voltage_v": 14.8, "current_a": 10},
        {"time_s": 10, "voltage_v": 14.8, "current_a": -3},
    ]
    with pytest.raises(ValueError):
        energy_from_log(log)
