"""Tests for choosing the forecast hours of a flight and adding the error margin."""

import pytest

from weather.flight_window import planning_wind, select_flight_window
from weather.open_meteo import WeatherError


def make_row(time_text, speed10=3.0, speed80=5.0, gust=6.0):
    # TEST DATA: invented numbers, not real weather.
    return {
        "time": time_text,
        "wind_speed_10m_ms": speed10, "wind_from_10m_deg": 270,
        "wind_speed_80m_ms": speed80, "wind_from_80m_deg": 270,
        "wind_gust_10m_ms": gust,
    }


HOURS = [make_row(f"2000-01-01T{h:02d}:00") for h in range(8, 15)]    # 08:00 to 14:00


def times(rows):
    return [row["time"][-5:] for row in rows]


def test_flight_inside_one_hour_uses_the_two_surrounding_hours():
    assert times(select_flight_window(HOURS, "2000-01-01T10:20", 20)) == ["10:00", "11:00"]


def test_flight_starting_exactly_on_the_hour():
    assert times(select_flight_window(HOURS, "2000-01-01T10:00", 30)) == ["10:00", "11:00"]


def test_flight_crossing_an_hour_uses_three_hours():
    assert times(select_flight_window(HOURS, "2000-01-01T10:50", 20)) == ["10:00", "11:00", "12:00"]


def test_takeoff_before_forecast_start_is_rejected():
    with pytest.raises(WeatherError):
        select_flight_window(HOURS, "2000-01-01T07:30", 20)


def test_landing_after_forecast_end_is_rejected():
    with pytest.raises(WeatherError):
        select_flight_window(HOURS, "2000-01-01T14:00", 20)


def test_zero_duration_is_rejected():
    with pytest.raises(ValueError):
        select_flight_window(HOURS, "2000-01-01T10:00", 0)


def test_margin_uses_the_larger_of_fixed_and_percentage():
    # Wind at 45 m is halfway between 3 and 5 = 4.0 m/s. 25% of 4 = 1.0, fixed minimum 1.0.
    result = planning_wind([make_row("2000-01-01T10:00")], 45, 8.0, 0.25, 1.0)
    assert result["forecast_speed_ms"] == pytest.approx(4.0)
    assert result["planning_speed_ms"] == pytest.approx(5.0)
    # Gust 6.0: 25% = 1.5 is larger than the fixed 1.0, so 6.0 + 1.5 = 7.5.
    assert result["planning_gust_ms"] == pytest.approx(7.5)


def test_strongest_hour_decides():
    rows = [make_row("2000-01-01T10:00", 2, 3), make_row("2000-01-01T11:00", 6, 8), make_row("2000-01-01T12:00", 3, 4)]
    result = planning_wind(rows, 45, 8.0, 0.25, 1.0)
    assert result["worst_hour"] == "2000-01-01T11:00"


def test_limit_flags():
    calm = planning_wind([make_row("2000-01-01T10:00")], 45, 8.0, 0.25, 1.0)
    assert calm["mean_wind_within_limit"] is True
    assert calm["gusts_within_limit"] is True
    gusty = planning_wind([make_row("2000-01-01T10:00", gust=7.0)], 45, 8.0, 0.25, 1.0)
    assert gusty["mean_wind_within_limit"] is True
    assert gusty["gusts_within_limit"] is False        # 7.0 + 1.75 = 8.75 is above 8.0


def test_wind_exactly_at_the_limit_is_still_within():
    # Boundary: planning speed 5.0 against a limit of 5.0.
    result = planning_wind([make_row("2000-01-01T10:00")], 45, 5.0, 0.25, 1.0)
    assert result["mean_wind_within_limit"] is True


def test_negative_margin_is_rejected():
    with pytest.raises(ValueError):
        planning_wind([make_row("2000-01-01T10:00")], 45, 8.0, -0.1, 1.0)


def test_empty_window_is_rejected():
    with pytest.raises(ValueError):
        planning_wind([], 45, 8.0, 0.25, 1.0)
