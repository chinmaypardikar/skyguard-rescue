"""Tests for the SIMULATED telemetry quality risk factor (Week 5 Step D)."""
import pytest

from risk_assessment.telemetry_risk import quality_risk_level


def risk_settings():
    return {"telemetry_critical_below": 50, "telemetry_high_below": 70, "telemetry_medium_below": 90}


def test_high_quality_is_low_risk():
    assert quality_risk_level(95, risk_settings()) == "LOW"


def test_quality_in_the_medium_band_is_medium_risk():
    assert quality_risk_level(80, risk_settings()) == "MEDIUM"


def test_quality_in_the_high_risk_band_is_high_risk():
    assert quality_risk_level(60, risk_settings()) == "HIGH"


def test_quality_below_the_critical_threshold_is_critical_risk():
    assert quality_risk_level(30, risk_settings()) == "CRITICAL"


def test_quality_exactly_at_a_threshold_belongs_to_the_better_band():
    assert quality_risk_level(50, risk_settings()) == "HIGH"
    assert quality_risk_level(70, risk_settings()) == "MEDIUM"
    assert quality_risk_level(90, risk_settings()) == "LOW"


def test_quality_outside_0_to_100_is_rejected():
    with pytest.raises(ValueError):
        quality_risk_level(150, risk_settings())
    with pytest.raises(ValueError):
        quality_risk_level(-5, risk_settings())


def test_invalid_threshold_ordering_is_rejected():
    bad_settings = {"telemetry_critical_below": 90, "telemetry_high_below": 70, "telemetry_medium_below": 50}
    with pytest.raises(ValueError):
        quality_risk_level(80, bad_settings)
