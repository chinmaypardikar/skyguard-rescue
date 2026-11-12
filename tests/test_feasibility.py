"""Tests for the energy feasibility verdict."""

import pytest

from energy_prediction.battery import usable_energy_wh
from energy_prediction.feasibility import assess_energy
from mission_planning.planner import plan_mission
from tests.test_config import valid_settings

LAND = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]


def make_plan():
    return plan_mission(LAND, settings=valid_settings())


def with_capacity(capacity_mah):
    settings = valid_settings()
    settings["battery"]["capacity_mah"] = capacity_mah
    return settings


def test_calm_mission_on_the_placeholder_battery_is_feasible():
    result = assess_energy(make_plan(), valid_settings(), 0.0, 0.0, 15.0)
    assert result["verdict"] == "FEASIBLE"
    assert result["predicted_energy_wh"] == pytest.approx(9.77, abs=0.02)


def test_worst_case_adds_the_model_error():
    result = assess_energy(make_plan(), valid_settings(), 0.0, 0.0, 15.0)
    assert result["worst_case_energy_wh"] == pytest.approx(result["predicted_energy_wh"] * 1.3)


def test_remaining_energy_and_percent_add_up():
    result = assess_energy(make_plan(), valid_settings(), 0.0, 0.0, 15.0)
    usable = usable_energy_wh(valid_settings()["battery"])
    assert result["remaining_expected_wh"] == pytest.approx(usable - result["predicted_energy_wh"])
    assert result["remaining_expected_percent"] == pytest.approx(result["remaining_expected_wh"] / usable * 100)


def test_the_three_verdicts_for_different_battery_sizes():
    plan = make_plan()
    assert assess_energy(plan, with_capacity(2000), 0.0, 0.0)["verdict"] == "FEASIBLE"
    assert assess_energy(plan, with_capacity(950), 0.0, 0.0)["verdict"] == "MARGINAL"
    assert assess_energy(plan, with_capacity(700), 0.0, 0.0)["verdict"] == "NOT FEASIBLE"


def test_verdict_changes_exactly_at_the_reserve_boundary():
    # Find the capacity at which the worst-case remaining energy equals the reserve.
    plan = make_plan()
    settings = valid_settings()
    worst = assess_energy(plan, settings, 0.0, 0.0)["worst_case_energy_wh"]
    usable_needed = worst / (1 - settings["battery"]["reserve_percent"] / 100)
    battery = settings["battery"]
    boundary_mah = usable_needed / (battery["health_factor"] * battery["cells"] * battery["nominal_cell_voltage_v"]) * 1000
    assert assess_energy(plan, with_capacity(boundary_mah * 1.001), 0.0, 0.0)["verdict"] == "FEASIBLE"
    assert assess_energy(plan, with_capacity(boundary_mah * 0.999), 0.0, 0.0)["verdict"] == "MARGINAL"


def test_wind_too_strong_is_not_feasible_even_with_plenty_of_battery():
    result = assess_energy(make_plan(), with_capacity(20000), 11.0, 90.0)
    assert result["verdict"] == "NOT FEASIBLE"
    assert result["all_legs_flyable"] is False
    assert any("Wind too strong" in reason for reason in result["reasons"])


def test_wind_costs_energy():
    calm = assess_energy(make_plan(), valid_settings(), 0.0, 0.0)
    windy = assess_energy(make_plan(), valid_settings(), 6.0, 90.0)
    assert windy["predicted_energy_wh"] > calm["predicted_energy_wh"]


def test_zero_model_error_makes_worst_case_equal_to_expected():
    settings = valid_settings()
    settings["drone"]["energy_model_error_fraction"] = 0.0
    result = assess_energy(make_plan(), settings, 0.0, 0.0)
    assert result["worst_case_energy_wh"] == pytest.approx(result["predicted_energy_wh"])


def test_cold_air_gives_a_warning_and_warm_air_does_not():
    cold = assess_energy(make_plan(), valid_settings(), 0.0, 0.0, 2.0)
    warm = assess_energy(make_plan(), valid_settings(), 0.0, 0.0, 20.0)
    assert len(cold["warnings"]) == 1
    assert warm["warnings"] == []


def test_every_verdict_comes_with_a_reason():
    for capacity in [2000, 950, 700]:
        result = assess_energy(make_plan(), with_capacity(capacity), 0.0, 0.0)
        assert len(result["reasons"]) >= 1


def test_impossible_inputs_are_rejected():
    settings = valid_settings()
    settings["drone"]["energy_model_error_fraction"] = -0.1
    with pytest.raises(ValueError):
        assess_energy(make_plan(), settings, 0.0, 0.0)
    with pytest.raises(ValueError):
        assess_energy(make_plan(), valid_settings(), 0.0, 0.0, -80.0)
    with pytest.raises(ValueError):
        assess_energy(make_plan(), valid_settings(), -2.0, 90.0)
