"""Chooses the forecast hours that cover a planned flight and adds a forecast-error margin.

Open-Meteo values are INSTANT values at each full hour, so a flight between two hours is
bracketed by the hour at or before take-off and the hour at or after landing.

The error margin is an ASSUMPTION, not a measurement. Replace it with the measured forecast
error once real wind has been logged during test flights.
"""

from datetime import datetime, timedelta

from weather.open_meteo import WeatherError
from weather.wind import wind_at_height


def select_flight_window(rows, start_text, duration_min):
    """Return the forecast rows that bracket the flight from start_text for duration_min."""
    if duration_min <= 0:
        raise ValueError(f"Flight duration must be above zero, got {duration_min}")
    if not rows:
        raise WeatherError("There are no forecast rows to choose from")

    start = datetime.fromisoformat(start_text)
    end = start + timedelta(minutes=duration_min)
    row_times = [datetime.fromisoformat(row["time"]) for row in rows]

    # The last forecast hour at or before take-off ...
    before = [i for i, t in enumerate(row_times) if t <= start]
    # ... and the first forecast hour at or after landing.
    after = [i for i, t in enumerate(row_times) if t >= end]
    if not before:
        raise WeatherError(f"The forecast starts after the planned take-off time {start_text}")
    if not after:
        raise WeatherError("The forecast ends before the planned landing time")

    return rows[before[-1]: after[0] + 1]


def _with_margin(value, error_fraction, error_min_ms):
    """Add the larger of a fixed margin and a percentage margin."""
    return value + max(error_min_ms, error_fraction * value)


def planning_wind(window_rows, height_m, wind_limit_ms, error_fraction, error_min_ms):
    """Worst wind in the flight window, with the forecast-error margin added."""
    if not window_rows:
        raise ValueError("There are no forecast rows in the flight window")
    if error_fraction < 0 or error_min_ms < 0:
        raise ValueError("Forecast error margins cannot be negative")
    if wind_limit_ms <= 0:
        raise ValueError("The wind limit must be above zero")

    # The hour with the strongest wind at flight height decides.
    worst_row, worst_wind = None, None
    for row in window_rows:
        wind = wind_at_height(row, height_m)
        if worst_wind is None or wind["speed_ms"] > worst_wind["speed_ms"]:
            worst_row, worst_wind = row, wind

    # Gusts are only forecast at 10 m. At flight height they are probably stronger,
    # so this is a lower bound and the margin matters even more.
    forecast_gust = max(row["wind_gust_10m_ms"] for row in window_rows)

    planning_speed = _with_margin(worst_wind["speed_ms"], error_fraction, error_min_ms)
    planning_gust = _with_margin(forecast_gust, error_fraction, error_min_ms)

    return {
        "hours_used": [row["time"] for row in window_rows],
        "worst_hour": worst_row["time"],
        "forecast_speed_ms": worst_wind["speed_ms"],
        "from_deg": worst_wind["from_deg"],
        "forecast_gust_10m_ms": forecast_gust,
        "planning_speed_ms": planning_speed,
        "planning_gust_ms": planning_gust,
        "wind_limit_ms": float(wind_limit_ms),
        "mean_wind_within_limit": planning_speed <= wind_limit_ms,
        "gusts_within_limit": planning_gust <= wind_limit_ms,
    }


if __name__ == "__main__":
    from pathlib import Path

    from app.config import load_settings
    from app.day3_files import load_json
    from mission_planning.planner import plan_mission
    from weather.open_meteo import parse_hourly
    from weather.wind import route_wind_analysis

    settings = load_settings()
    saved = load_json(Path(__file__).resolve().parent.parent / "data" / "weather_latest.json")
    rows = parse_hourly(saved["raw"])

    # SIMULATED example land; take-off 50 minutes after the 10:00 forecast hour.
    land = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]
    plan = plan_mission(land)
    start = datetime.fromisoformat(rows[10]["time"]) + timedelta(minutes=50)
    start_text = start.strftime("%Y-%m-%dT%H:%M")
    duration = plan["estimates"]["flight_time_min"] + 10     # ASSUMED 10 min for take-off, landing, hover

    window = select_flight_window(rows, start_text, duration)
    wind_settings = settings["wind"]
    result = planning_wind(
        window, plan["spacing"]["altitude_m"], wind_settings["limit_ms"],
        wind_settings["forecast_error_fraction"], wind_settings["forecast_error_min_ms"],
    )

    print(f"Data: {saved['data_source']}")
    print(f"Planned take-off : {start_text}, flight window {duration:.0f} min (ASSUMED +10 min buffer)")
    print(f"Forecast hours used: {', '.join(t[-5:] for t in result['hours_used'])}")
    print(f"Strongest hour     : {result['worst_hour'][-5:]}")
    print(f"Forecast wind at {plan['spacing']['altitude_m']:.0f} m : {result['forecast_speed_ms']:.1f} m/s from {result['from_deg']:.0f} deg")
    print(f"Forecast gust (10 m): {result['forecast_gust_10m_ms']:.1f} m/s")
    print(f"Planning wind (with ASSUMED error margin): {result['planning_speed_ms']:.1f} m/s")
    print(f"Planning gust (with ASSUMED error margin): {result['planning_gust_ms']:.1f} m/s")
    print(f"Wind limit (ASSUMED): {result['wind_limit_ms']:.1f} m/s")
    print(f"Mean wind within limit: {result['mean_wind_within_limit']}")
    print(f"Gusts within limit    : {result['gusts_within_limit']}")

    analysis = route_wind_analysis(
        plan["route"]["legs"], result["planning_speed_ms"], result["from_deg"]
    )
    print(f"Strongest headwind on route : {analysis['max_headwind_ms']:.1f} m/s")
    print(f"Strongest crosswind on route: {analysis['max_crosswind_ms']:.1f} m/s")
