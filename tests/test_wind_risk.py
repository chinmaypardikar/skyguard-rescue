"""Tests for mapping the planning-wind result to a risk level (Week 5 Step B)."""
import pytest

from risk_assessment.wind_risk import wind_risk_level


def risk_settings():
    return {"wind_medium_fraction": 0.5, "wind_high_fraction": 0.8}


def wind_result(speed_ms, gust_ms, limit_ms=8.0, mean_ok=True, gusts_ok=True):
    return {
        "mean_wind_within_limit": mean_ok,
        "gusts_within_limit": gusts_ok,
        "planning_speed_ms": speed_ms,
        "planning_gust_ms": gust_ms,
        "wind_limit_ms": limit_ms,
    }


def test_calm_wind_well_under_limit_is_low_risk():
    result = wind_result(speed_ms=2.0, gust_ms=3.0)
    assert wind_risk_level(result, risk_settings()) == "LOW"


def test_wind_around_half_the_limit_is_medium_risk():
    result = wind_result(speed_ms=4.5, gust_ms=5.0)
    assert wind_risk_level(result, risk_settings()) == "MEDIUM"


def test_wind_close_to_the_limit_is_high_risk():
    result = wind_result(speed_ms=7.0, gust_ms=7.0)
    assert wind_risk_level(result, risk_settings()) == "HIGH"


def test_mean_wind_over_the_limit_is_critical_regardless_of_the_fraction():
    result = wind_result(speed_ms=2.0, gust_ms=2.0, mean_ok=False)
    assert wind_risk_level(result, risk_settings()) == "CRITICAL"


def test_gusts_over_the_limit_is_critical_regardless_of_the_fraction():
    result = wind_result(speed_ms=2.0, gust_ms=2.0, gusts_ok=False)
    assert wind_risk_level(result, risk_settings()) == "CRITICAL"


def test_gust_fraction_is_used_when_it_is_worse_than_the_mean_fraction():
    result = wind_result(speed_ms=1.0, gust_ms=7.0)
    assert wind_risk_level(result, risk_settings()) == "HIGH"


def test_invalid_threshold_ordering_is_rejected():
    bad_settings = {"wind_medium_fraction": 0.9, "wind_high_fraction": 0.5}
    with pytest.raises(ValueError):
        wind_risk_level(wind_result(2.0, 2.0), bad_settings)
