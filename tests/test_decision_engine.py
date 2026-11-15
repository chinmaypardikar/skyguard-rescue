import pytest

from recovery.decision_engine import (
    basic_recovery_decision,
    has_safe_alternative_location,
    recovery_decision,
)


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


def test_return_home_confirmed_when_energy_feasible():
    result = recovery_decision(
        {"overall_risk": "HIGH", "driving_factors": ["energy"]},
        {"verdict": "FEASIBLE"},
    )
    assert result["decision"] == "RETURN_HOME"
    assert result["notes"] == []


def test_return_home_confirmed_with_note_when_energy_marginal():
    result = recovery_decision(
        {"overall_risk": "HIGH", "driving_factors": ["wind"]},
        {"verdict": "MARGINAL"},
    )
    assert result["decision"] == "RETURN_HOME"
    assert len(result["notes"]) == 1
    assert "MARGINAL" in result["notes"][0]


def test_non_return_home_decision_unaffected_by_energy_verdict():
    result = recovery_decision(
        {"overall_risk": "LOW", "driving_factors": []},
        {"verdict": "NOT FEASIBLE"},
    )
    assert result["decision"] == "CONTINUE_MISSION"
    assert result["notes"] == []


def test_energy_verdict_included_in_result():
    result = recovery_decision(
        {"overall_risk": "HIGH", "driving_factors": ["energy"]},
        {"verdict": "FEASIBLE"},
    )
    assert result["energy_verdict"] == "FEASIBLE"


def test_driving_factors_and_risk_passed_through_from_baseline():
    result = recovery_decision(
        {"overall_risk": "CRITICAL", "driving_factors": ["perception"]},
        {"verdict": "FEASIBLE"},
    )
    assert result["overall_risk"] == "CRITICAL"
    assert result["driving_factors"] == ["perception"]


def test_has_safe_alternative_location_true_when_one_clear():
    candidates = [{"status": "HAZARD_NEARBY"}, {"status": "CLEAR"}]
    assert has_safe_alternative_location(candidates) is True


def test_has_safe_alternative_location_false_when_none_clear():
    candidates = [{"status": "HAZARD_NEARBY"}, {"status": "HAZARD_OVERLAP"}]
    assert has_safe_alternative_location(candidates) is False


def test_has_safe_alternative_location_false_when_empty():
    assert has_safe_alternative_location([]) is False


def test_alternative_location_confirmed_when_clear_candidate_exists():
    result = recovery_decision(
        {"overall_risk": "HIGH", "driving_factors": ["energy"]},
        {"verdict": "NOT FEASIBLE"},
        [{"status": "HAZARD_NEARBY"}, {"status": "CLEAR"}],
    )
    assert result["decision"] == "CONSIDER_ALTERNATIVE_RECOVERY_LOCATION"
    assert len(result["notes"]) == 2
    assert "CLEAR" in result["notes"][-1]


def test_alternative_location_escalates_when_no_clear_candidate():
    result = recovery_decision(
        {"overall_risk": "HIGH", "driving_factors": ["energy"]},
        {"verdict": "NOT FEASIBLE"},
        [{"status": "HAZARD_NEARBY"}, {"status": "HAZARD_OVERLAP"}],
    )
    assert result["decision"] == "REQUEST_HUMAN_INTERVENTION"
    assert "No CLEAR landing candidate" in result["notes"][-1]


def test_alternative_location_escalates_when_no_candidate_data_provided():
    result = recovery_decision(
        {"overall_risk": "HIGH", "driving_factors": ["energy"]},
        {"verdict": "NOT FEASIBLE"},
        None,
    )
    assert result["decision"] == "REQUEST_HUMAN_INTERVENTION"
    assert "No landing-candidate safety data" in result["notes"][-1]


def test_candidate_data_irrelevant_when_decision_not_alternative_location():
    result = recovery_decision(
        {"overall_risk": "HIGH", "driving_factors": ["energy"]},
        {"verdict": "FEASIBLE"},
        None,
    )
    assert result["decision"] == "RETURN_HOME"
    assert result["notes"] == []


def test_explanation_is_reason_alone_when_no_notes():
    result = recovery_decision(
        {"overall_risk": "HIGH", "driving_factors": ["energy"]},
        {"verdict": "FEASIBLE"},
    )
    assert result["explanation"] == result["reason"]


def test_explanation_combines_reason_and_notes():
    result = recovery_decision(
        {"overall_risk": "HIGH", "driving_factors": ["energy"]},
        {"verdict": "NOT FEASIBLE"},
        [{"status": "CLEAR"}],
    )
    assert result["reason"] in result["explanation"]
    for note in result["notes"]:
        assert note in result["explanation"]


def test_explanation_present_for_low_risk_continue_mission():
    result = recovery_decision(
        {"overall_risk": "LOW", "driving_factors": []},
        {"verdict": "FEASIBLE"},
    )
    assert result["explanation"] == "Overall mission risk is LOW; baseline policy recommends CONTINUE_MISSION."
