"""Tests for the Week 5 Step A mission risk aggregation."""
from risk_assessment.mission_risk import assess_mission_risk


def test_feasible_energy_gives_low_overall_risk():
    result = assess_mission_risk({"verdict": "FEASIBLE"})
    assert result["overall_risk"] == "LOW"


def test_marginal_energy_gives_medium_overall_risk():
    result = assess_mission_risk({"verdict": "MARGINAL"})
    assert result["overall_risk"] == "MEDIUM"


def test_not_feasible_energy_gives_critical_overall_risk():
    result = assess_mission_risk({"verdict": "NOT FEASIBLE"})
    assert result["overall_risk"] == "CRITICAL"
    assert result["driving_factors"] == ["energy"]
