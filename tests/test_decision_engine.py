import pytest

from recovery.decision_engine import basic_recovery_decision


def test_low_risk_continues_mission():
    result = basic_recovery_decision({"overall_risk": "LOW", "driving_factors": []})
    assert result["decision"] == "CONTINUE_MISSION"


def test_medium_risk_reroutes():
    result = basic_recovery_decision({"overall_risk": "MEDIUM", "driving_factors": ["wind"]})
    assert result["decision"] == "REROUTE"


def test_high_risk_returns_home():
    result = basic_recovery_decision({"overall_risk": "HIGH", "driving_factors": ["energy"]})
    assert result["decision"] == "RETURN_HOME"


def test_critical_risk_requests_human_intervention():
    result = basic_recovery_decision({"overall_risk": "CRITICAL", "driving_factors": ["energy"]})
    assert result["decision"] == "REQUEST_HUMAN_INTERVENTION"


def test_driving_factors_passed_through_unchanged():
    result = basic_recovery_decision(
        {"overall_risk": "CRITICAL", "driving_factors": ["perception", "energy"]}
    )
    assert result["driving_factors"] == ["perception", "energy"]


def test_reason_mentions_risk_and_decision():
    result = basic_recovery_decision({"overall_risk": "HIGH", "driving_factors": ["energy"]})
    assert "HIGH" in result["reason"]
    assert "RETURN_HOME" in result["reason"]


def test_overall_risk_included_in_result():
    result = basic_recovery_decision({"overall_risk": "MEDIUM", "driving_factors": []})
    assert result["overall_risk"] == "MEDIUM"


def test_missing_overall_risk_raises():
    with pytest.raises(ValueError):
        basic_recovery_decision({"driving_factors": []})


def test_unknown_risk_level_raises():
    with pytest.raises(ValueError):
        basic_recovery_decision({"overall_risk": "SEVERE", "driving_factors": []})


def test_missing_driving_factors_defaults_to_empty_list():
    result = basic_recovery_decision({"overall_risk": "LOW"})
    assert result["driving_factors"] == []
