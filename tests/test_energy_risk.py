"""Tests for mapping the energy feasibility verdict to a risk level (Week 5 Step A)."""
import pytest

from risk_assessment.energy_risk import energy_risk_level


def test_feasible_is_low_risk():
    assert energy_risk_level({"verdict": "FEASIBLE"}) == "LOW"


def test_marginal_is_medium_risk():
    assert energy_risk_level({"verdict": "MARGINAL"}) == "MEDIUM"


def test_not_feasible_is_critical_risk():
    assert energy_risk_level({"verdict": "NOT FEASIBLE"}) == "CRITICAL"


def test_unknown_verdict_is_rejected():
    with pytest.raises(ValueError):
        energy_risk_level({"verdict": "SOMETHING ELSE"})


def test_missing_verdict_key_is_rejected():
    with pytest.raises(KeyError):
        energy_risk_level({})
