"""Tests for the wind maths."""

import pytest

from weather.wind import (
    components_to_wind,
    leg_wind,
    route_wind_analysis,
    wind_at_height,
    wind_components,
)


def test_wind_from_north_blows_south():
    u, v = wind_components(5, 0)
    assert u == pytest.approx(0.0, abs=1e-9)
    assert v == pytest.approx(-5.0)


def test_wind_from_west_blows_east():
    u, v = wind_components(5, 270)
    assert u == pytest.approx(5.0)
    assert v == pytest.approx(0.0, abs=1e-9)


def test_components_round_trip():
    for from_deg in [0, 45, 90, 135, 200, 270, 359]:
        u, v = wind_components(6.0, from_deg)
        speed, back = components_to_wind(u, v)
        assert speed == pytest.approx(6.0)
        assert back == pytest.approx(from_deg, abs=1e-6)


def test_headwind_and_tailwind():
    assert leg_wind(0, 5, 0)["headwind_ms"] == pytest.approx(5.0)      # flying north, wind from north
    assert leg_wind(0, 5, 180)["headwind_ms"] == pytest.approx(-5.0)   # wind from south = tailwind
    assert leg_wind(90, 5, 270)["headwind_ms"] == pytest.approx(-5.0)  # flying east, wind from west
    assert leg_wind(90, 5, 90)["headwind_ms"] == pytest.approx(5.0)


def test_pure_crosswind():
    result = leg_wind(0, 5, 90)                                        # flying north, wind from east
    assert result["headwind_ms"] == pytest.approx(0.0, abs=1e-9)
    assert result["crosswind_ms"] == pytest.approx(5.0)


def test_45_degree_wind_splits_equally():
    result = leg_wind(0, 10, 45)
    assert result["headwind_ms"] == pytest.approx(7.071, abs=0.001)
    assert result["crosswind_ms"] == pytest.approx(7.071, abs=0.001)


def test_calm_wind_gives_zero():
    result = leg_wind(123, 0, 0)
    assert result["headwind_ms"] == pytest.approx(0.0)
    assert result["crosswind_ms"] == pytest.approx(0.0)


def make_row(speed10, from10, speed80, from80):
    return {
        "wind_speed_10m_ms": speed10, "wind_from_10m_deg": from10,
        "wind_speed_80m_ms": speed80, "wind_from_80m_deg": from80,
    }


def test_wind_at_height_halfway_between_levels():
    wind = wind_at_height(make_row(3, 270, 5, 270), 45)
    assert wind["speed_ms"] == pytest.approx(4.0)
    assert wind["from_deg"] == pytest.approx(270.0)


def test_wind_at_the_two_forecast_heights_matches_the_forecast():
    row = make_row(3, 270, 5, 250)
    low = wind_at_height(row, 10)
    high = wind_at_height(row, 80)
    assert low["speed_ms"] == pytest.approx(3.0)
    assert high["speed_ms"] == pytest.approx(5.0)
    assert high["from_deg"] == pytest.approx(250.0)


def test_direction_blending_works_across_north():
    # 350 and 10 degrees are both almost north. The blend must be about 0, never about 180.
    wind = wind_at_height(make_row(4, 350, 4, 10), 45)
    distance_from_north = min(wind["from_deg"], 360 - wind["from_deg"])
    assert distance_from_north < 0.01


def test_height_outside_forecast_levels_is_rejected():
    row = make_row(3, 270, 5, 270)
    with pytest.raises(ValueError):
        wind_at_height(row, 5)
    with pytest.raises(ValueError):
        wind_at_height(row, 120)


def test_negative_wind_speed_is_rejected():
    with pytest.raises(ValueError):
        wind_components(-1, 90)


def test_route_analysis_out_and_back_cancels_on_average():
    legs = [
        {"from_id": 0, "to_id": 1, "length_m": 100.0, "heading_deg": 0.0},
        {"from_id": 1, "to_id": 2, "length_m": 100.0, "heading_deg": 180.0},
    ]
    result = route_wind_analysis(legs, 5, 0)       # wind from north
    assert result["max_headwind_ms"] == pytest.approx(5.0)
    assert result["max_tailwind_ms"] == pytest.approx(5.0)
    assert result["max_crosswind_ms"] == pytest.approx(0.0, abs=1e-9)
    assert result["mean_headwind_ms"] == pytest.approx(0.0, abs=1e-9)


def test_route_analysis_skips_zero_length_legs():
    legs = [
        {"from_id": 0, "to_id": 1, "length_m": 0.0, "heading_deg": 0.0},
        {"from_id": 1, "to_id": 2, "length_m": 50.0, "heading_deg": 90.0},
    ]
    result = route_wind_analysis(legs, 4, 90)      # flying east into wind from the east
    assert len(result["legs"]) == 1
    assert result["max_headwind_ms"] == pytest.approx(4.0)


def test_route_with_no_usable_legs_is_rejected():
    with pytest.raises(ValueError):
        route_wind_analysis([], 4, 90)
