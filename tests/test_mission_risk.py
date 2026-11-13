"""Tests for the Week 5 mission risk aggregation (energy + wind + perception)."""
from risk_assessment.mission_risk import assess_mission_risk


def risk_settings():
    return {"wind_medium_fraction": 0.5, "wind_high_fraction": 0.8}


def calm_wind():
    return {"mean_wind_within_limit": True, "gusts_within_limit": True,
            "planning_speed_ms": 2.0, "planning_gust_ms": 3.0, "wind_limit_ms": 8.0}


def strong_wind():
    return {"mean_wind_within_limit": False, "gusts_within_limit": True,
            "planning_speed_ms": 9.0, "planning_gust_ms": 9.5, "wind_limit_ms": 8.0}


def test_feasible_energy_and_calm_wind_give_low_overall_risk():
    result = assess_mission_risk({"verdict": "FEASIBLE"}, calm_wind(), risk_settings())
    assert result["overall_risk"] == "LOW"


def test_not_feasible_energy_gives_critical_overall_risk_even_with_calm_wind():
    result = assess_mission_risk({"verdict": "NOT FEASIBLE"}, calm_wind(), risk_settings())
    assert result["overall_risk"] == "CRITICAL"
    assert result["driving_factors"] == ["energy"]


def test_wind_over_the_limit_gives_critical_overall_risk_even_with_feasible_energy():
    result = assess_mission_risk({"verdict": "FEASIBLE"}, strong_wind(), risk_settings())
    assert result["overall_risk"] == "CRITICAL"
    assert result["driving_factors"] == ["wind"]


def test_both_factors_critical_lists_both_as_driving_factors():
    result = assess_mission_risk({"verdict": "NOT FEASIBLE"}, strong_wind(), risk_settings())
    assert result["overall_risk"] == "CRITICAL"
    assert sorted(result["driving_factors"]) == ["energy", "wind"]


def test_perception_factor_is_left_out_when_not_given():
    result = assess_mission_risk({"verdict": "FEASIBLE"}, calm_wind(), risk_settings())
    assert "perception" not in result["factor_levels"]


def test_clear_perception_does_not_raise_an_otherwise_low_risk():
    result = assess_mission_risk(
        {"verdict": "FEASIBLE"}, calm_wind(), risk_settings(),
        perception_result={"decision": "CONTINUE_DESCENT"},
    )
    assert result["overall_risk"] == "LOW"
    assert "perception" in result["factor_levels"]


def test_abort_landing_perception_makes_the_overall_risk_critical():
    result = assess_mission_risk(
        {"verdict": "FEASIBLE"}, calm_wind(), risk_settings(),
        perception_result={"decision": "ABORT_LANDING"},
    )
    assert result["overall_risk"] == "CRITICAL"
    assert result["driving_factors"] == ["perception"]
