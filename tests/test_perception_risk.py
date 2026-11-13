"""Tests for mapping the descent-monitor decision to a risk level (Week 5 Step C)."""
import pytest

from risk_assessment.perception_risk import perception_risk_level


def test_continue_descent_is_low_risk():
    assert perception_risk_level({"decision": "CONTINUE_DESCENT"}) == "LOW"


def test_hold_and_reassess_is_medium_risk():
    assert perception_risk_level({"decision": "HOLD_AND_REASSESS"}) == "MEDIUM"


def test_abort_landing_is_critical_risk():
    assert perception_risk_level({"decision": "ABORT_LANDING"}) == "CRITICAL"


def test_unknown_decision_is_rejected():
    with pytest.raises(ValueError):
        perception_risk_level({"decision": "SOMETHING ELSE"})
