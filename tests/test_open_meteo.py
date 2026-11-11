"""Tests for the Open-Meteo weather module. No internet is used in these tests."""

import copy

import pytest

from weather.open_meteo import HOURLY_VARIABLES, WeatherError, build_params, parse_hourly

# TEST FIXTURE: invented numbers that only copy the SHAPE of an Open-Meteo reply.
# They are NOT real weather data.
FIXTURE = {
    "hourly": {
        "time": ["2000-01-01T00:00", "2000-01-01T01:00", "2000-01-01T02:00"],
        "temperature_2m": [5.0, 5.5, 6.0],
        "wind_speed_10m": [3.0, 4.0, 5.0],
        "wind_speed_80m": [4.5, 5.5, 6.5],
        "wind_direction_10m": [270, 280, 290],
        "wind_direction_80m": [275, 285, 295],
        "wind_gusts_10m": [6.0, 7.0, 8.0],
    }
}


def test_parse_gives_one_row_per_hour():
    rows = parse_hourly(FIXTURE)
    assert len(rows) == 3
    assert rows[1]["wind_speed_10m_ms"] == 4.0
    assert rows[2]["wind_from_80m_deg"] == 295
    assert rows[0]["time"] == "2000-01-01T00:00"


def test_missing_variable_is_rejected():
    broken = copy.deepcopy(FIXTURE)
    del broken["hourly"]["wind_gusts_10m"]
    with pytest.raises(WeatherError):
        parse_hourly(broken)


def test_wrong_length_is_rejected():
    broken = copy.deepcopy(FIXTURE)
    broken["hourly"]["wind_speed_10m"] = [3.0, 4.0]
    with pytest.raises(WeatherError):
        parse_hourly(broken)


def test_missing_values_are_rejected():
    broken = copy.deepcopy(FIXTURE)
    broken["hourly"]["wind_speed_80m"][1] = None
    with pytest.raises(WeatherError):
        parse_hourly(broken)


def test_reply_without_hourly_section_is_rejected():
    with pytest.raises(WeatherError):
        parse_hourly({"error": True})


def test_params_ask_for_metres_per_second_and_all_variables():
    params = build_params(52.52, 13.41)
    assert params["wind_speed_unit"] == "ms"
    for name in HOURLY_VARIABLES:
        assert name in params["hourly"]


def test_impossible_coordinates_are_rejected():
    with pytest.raises(ValueError):
        build_params(95, 13.41)
    with pytest.raises(ValueError):
        build_params(52.52, 200)
