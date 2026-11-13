"""Tests for combining risk factors into one overall risk (Week 5 Step A)."""
import pytest

from risk_assessment.risk_levels import combine_risk_levels


def test_single_factor_passes_through():
    result = combine_risk_levels({"energy": "LOW"})
    assert result["overall_risk"] == "LOW"
    assert result["driving_factors"] == ["energy"]


def test_overall_risk_is_the_worst_factor_not_an_average():
    result = combine_risk_levels({"energy": "LOW", "wind": "CRITICAL", "gps": "MEDIUM"})
    assert result["overall_risk"] == "CRITICAL"
    assert result["driving_factors"] == ["wind"]


def test_two_factors_tied_for_worst_are_both_listed():
    result = combine_risk_levels({"energy": "HIGH", "wind": "HIGH", "gps": "LOW"})
    assert result["overall_risk"] == "HIGH"
    assert sorted(result["driving_factors"]) == ["energy", "wind"]


def test_factor_levels_are_returned_unchanged():
    levels = {"energy": "MEDIUM", "wind": "LOW"}
    result = combine_risk_levels(levels)
    assert result["factor_levels"] == levels


def test_empty_factor_levels_is_rejected():
    with pytest.raises(ValueError):
        combine_risk_levels({})


def test_an_unknown_risk_level_is_rejected():
    with pytest.raises(ValueError):
        combine_risk_levels({"energy": "SEVERE"})
