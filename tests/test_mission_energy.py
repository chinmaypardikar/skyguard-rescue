"""Tests for the mission energy model."""

import pytest

from energy_prediction.hover import hover_power_w
from energy_prediction.mission_energy import (
    PHASE_NAMES,
    climb_energy,
    descent_energy,
    forward_flight_power_w,
    leg_energy,
    predict_mission_energy,
)
from mission_planning.planner import plan_mission
from tests.test_config import valid_settings
from weather.wind import wind_components

LAND = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]
EAST_LEG = {"from_id": 1, "to_id": 2, "length_m": 100.0, "heading_deg": 90.0}


def drone():
    return valid_settings()["drone"]


def make_plan():
    return plan_mission(LAND, settings=valid_settings())


def test_forward_power_at_zero_air_speed_equals_hover_power():
    assert forward_flight_power_w(drone(), 0.0) == pytest.approx(hover_power_w(drone()))


def test_faster_air_speed_needs_more_power():
    assert forward_flight_power_w(drone(), 5) < forward_flight_power_w(drone(), 10) < forward_flight_power_w(drone(), 15)


def test_climb_takes_altitude_divided_by_climb_rate_and_costs_more_than_hovering():
    result = climb_energy(drone(), 30)
    assert result["time_s"] == pytest.approx(15.0)
    hover_energy = hover_power_w(drone()) * 15 / 3600
    assert result["energy_wh"] > hover_energy


def test_descent_is_counted_at_hover_power():
    result = descent_energy(drone(), 30)
    assert result["time_s"] == pytest.approx(20.0)
    assert result["energy_wh"] == pytest.approx(hover_power_w(drone()) * 20 / 3600)


def test_leg_time_is_length_divided_by_ground_speed():
    result = leg_energy(drone(), EAST_LEG, 5.0, 0.0, 0.0)
    assert result["time_s"] == pytest.approx(20.0)
    assert result["air_speed_ms"] == pytest.approx(5.0)
    assert result["energy_wh"] == pytest.approx(result["power_w"] * 20 / 3600)


def test_headwind_costs_more_than_calm_and_calm_more_than_tailwind():
    head_u, head_v = wind_components(4, 90)     # wind from the east, drone flying east
    tail_u, tail_v = wind_components(4, 270)    # wind from the west, drone flying east
    head = leg_energy(drone(), EAST_LEG, 5.0, head_u, head_v)
    calm = leg_energy(drone(), EAST_LEG, 5.0, 0.0, 0.0)
    tail = leg_energy(drone(), EAST_LEG, 5.0, tail_u, tail_v)
    assert head["air_speed_ms"] == pytest.approx(9.0)
    assert tail["air_speed_ms"] == pytest.approx(1.0)
    assert head["energy_wh"] > calm["energy_wh"] > tail["energy_wh"]


def test_headwind_costs_more_than_the_same_tailwind_saves():
    head_u, head_v = wind_components(4, 90)
    tail_u, tail_v = wind_components(4, 270)
    head = leg_energy(drone(), EAST_LEG, 5.0, head_u, head_v)["energy_wh"]
    tail = leg_energy(drone(), EAST_LEG, 5.0, tail_u, tail_v)["energy_wh"]
    calm = leg_energy(drone(), EAST_LEG, 5.0, 0.0, 0.0)["energy_wh"]
    assert head + tail > 2 * calm


def test_air_speed_above_the_maximum_makes_the_leg_not_flyable():
    u, v = wind_components(11, 90)             # 5 + 11 = 16 m/s of air speed, maximum is 15
    assert leg_energy(drone(), EAST_LEG, 5.0, u, v)["feasible"] is False
    u, v = wind_components(10, 90)             # exactly 15 m/s is still allowed
    assert leg_energy(drone(), EAST_LEG, 5.0, u, v)["feasible"] is True


def test_mission_has_all_phases_and_totals_add_up():
    result = predict_mission_energy(make_plan(), drone(), 5.0, 0.0, 0.0)
    assert list(result["phases"].keys()) == PHASE_NAMES
    assert result["total_energy_wh"] == pytest.approx(sum(p["energy_wh"] for p in result["phases"].values()))
    assert result["total_time_s"] == pytest.approx(sum(p["time_s"] for p in result["phases"].values()))


def test_calm_mission_energy_for_the_example_land():
    result = predict_mission_energy(make_plan(), drone(), 5.0, 0.0, 0.0)
    assert result["total_energy_wh"] == pytest.approx(9.77, abs=0.02)
    assert result["all_legs_flyable"] is True


def test_wind_increases_the_mission_energy():
    calm = predict_mission_energy(make_plan(), drone(), 5.0, 0.0, 0.0)
    windy = predict_mission_energy(make_plan(), drone(), 5.0, 6.0, 90.0)
    assert windy["total_energy_wh"] > calm["total_energy_wh"]


def test_very_strong_wind_is_reported_as_not_flyable():
    result = predict_mission_energy(make_plan(), drone(), 5.0, 11.0, 90.0)
    assert result["all_legs_flyable"] is False
    assert len(result["infeasible_legs"]) > 0


def test_phases_use_the_right_legs():
    plan = make_plan()
    result = predict_mission_energy(plan, drone(), 5.0, 0.0, 0.0)
    legs = plan["route"]["legs"]
    # The first leg is outbound and the last leg is the return: check their times.
    assert result["phases"]["outbound"]["time_s"] == pytest.approx(legs[0]["length_m"] / 5.0)
    assert result["phases"]["return"]["time_s"] == pytest.approx(legs[-1]["length_m"] / 5.0)


def test_impossible_inputs_are_rejected():
    with pytest.raises(ValueError):
        forward_flight_power_w(drone(), -1)
    with pytest.raises(ValueError):
        climb_energy(drone(), 0)
    with pytest.raises(ValueError):
        descent_energy(drone(), -5)
    with pytest.raises(ValueError):
        leg_energy(drone(), EAST_LEG, 0, 0.0, 0.0)
    broken = drone()
    broken["climb_rate_ms"] = 0
    with pytest.raises(ValueError):
        climb_energy(broken, 30)
    with pytest.raises(ValueError):
        predict_mission_energy(make_plan(), drone(), 5.0, -3.0, 90.0)
