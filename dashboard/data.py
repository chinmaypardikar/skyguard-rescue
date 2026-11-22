"""
Week 7 Step B: assemble real mission results into one consolidated dict
for the dashboard to display.

build_dashboard_summary() is pure data assembly - no file access, no
network, no Streamlit - so it is tested the same way as every other
module in this project.

run_demo_mission() is the thin "run the real pipeline" function: it
calls the actual weather/mission/energy/risk/recovery modules in the
same sequence already used in energy_prediction/feasibility.py's own
demo, then hands the results to build_dashboard_summary(). This part
needs real settings and a saved weather forecast to run, so it is
exercised by actually running the dashboard rather than by a unit test.
"""

from datetime import datetime, timedelta
from functools import partial
from pathlib import Path

from app.config import load_settings
from dashboard.geo import bounding_box_span_m
from energy_prediction.feasibility import assess_energy
from mission_planning.planner import plan_mission
from recovery.decision_engine import recovery_decision
from risk_assessment.mission_risk import assess_mission_risk
from weather.flight_window import planning_wind, select_flight_window
from weather.open_meteo import WeatherError, fetch_forecast
from weather.service import get_forecast

# A live fetch normally asks Open-Meteo for only 1 day of hourly forecast
# (weather.open_meteo.fetch_forecast's default). That is not always enough
# room for an arbitrary drawn mission's planned take-off + flight duration
# to fit inside the forecast window (see select_flight_window()), so the
# live path here asks for a few days' worth of hours instead, to leave
# plenty of margin regardless of mission size or time of day.
LIVE_FORECAST_DAYS = 3
_fetch_with_margin = partial(fetch_forecast, forecast_days=LIVE_FORECAST_DAYS)


DEMO_LAND = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]  # SIMULATED example land


def get_demo_plan():
    """Return the mission plan for the SIMULATED example land used by run_demo_mission()."""
    return plan_mission(DEMO_LAND)


def build_route_points(plan):
    """
    Pure function: extract plotting-ready coordinates from a mission plan
    (as returned by mission_planning.planner.plan_mission()), for drawing
    a route map. No plotting library used here - just plain data.

    Returns a dict:
        {
            "land_boundary": [(x, y), ...] - inspection area corners, closed
                (the first corner repeated at the end, so a line plot of
                these points draws a closed shape),
            "waypoints": [{"x": .., "y": .., "type": ..}, ...],
            "legs": [{"x1": .., "y1": .., "x2": .., "y2": ..}, ...],
        }
    """
    land = plan["land"]["corners"]
    land_boundary = list(land) + [land[0]]

    waypoints_by_id = {wp["id"]: wp for wp in plan["waypoints"]}
    waypoints = [{"x": wp["x"], "y": wp["y"], "type": wp["type"]} for wp in plan["waypoints"]]

    legs = []
    for leg in plan["route"]["legs"]:
        start = waypoints_by_id[leg["from_id"]]
        end = waypoints_by_id[leg["to_id"]]
        legs.append({"x1": start["x"], "y1": start["y"], "x2": end["x"], "y2": end["y"]})

    return {
        "land_boundary": land_boundary,
        "waypoints": waypoints,
        "legs": legs,
    }


def build_dashboard_summary(forecast, wind_result, energy_result, mission_risk_result,
                            recovery_result, start_text, latitude=None, longitude=None,
                            battery_color=None):
    """
    Pure function: combine already-computed results into one dict the
    dashboard can display directly, with no further lookups needed.

    forecast: result of weather.service.get_forecast()
    wind_result: result of weather.flight_window.planning_wind()
    energy_result: result of energy_prediction.feasibility.assess_energy()
    mission_risk_result: result of risk_assessment.mission_risk.assess_mission_risk()
    recovery_result: result of recovery.decision_engine.recovery_decision()
    start_text: the planned take-off time, as a string
    latitude/longitude: the real-world location this forecast was fetched
        for, so the dashboard can show WHERE these numbers apply (optional -
        None if not known).
    battery_color: GREEN/YELLOW/ORANGE/RED from battery_color_level(), for a
        friendly colour-coded battery display (optional - None if not known).
    """
    factor_levels = mission_risk_result["factor_levels"]

    return {
        "forecast_source": forecast["source"],
        "forecast_age_hours": forecast["age_hours"],
        "forecast_usable": forecast.get("usable_for_flight_decision", True),
        "forecast_warnings": forecast.get("warnings", []),
        "forecast_latitude": latitude,
        "forecast_longitude": longitude,
        "take_off_time": start_text,
        "wind_speed_ms": wind_result["planning_speed_ms"],
        "wind_gust_ms": wind_result.get("planning_gust_ms"),
        "wind_from_deg": wind_result["from_deg"],
        "energy_verdict": energy_result["verdict"],
        "energy_reasons": energy_result["reasons"],
        "remaining_worst_case_percent": energy_result["remaining_worst_case_percent"],
        "remaining_worst_case_wh": energy_result.get("remaining_worst_case_wh"),
        "reserve_energy_wh": energy_result.get("reserve_energy_wh"),
        "battery_color_level": battery_color,
        "energy_risk_level": factor_levels.get("energy"),
        "wind_risk_level": factor_levels.get("wind"),
        "overall_risk": mission_risk_result["overall_risk"],
        "driving_factors": mission_risk_result["driving_factors"],
        "decision": recovery_result["decision"],
        "explanation": recovery_result["explanation"],
    }


def battery_color_level(remaining_percent, battery_settings):
    """
    Pure function: classify a remaining-battery percentage (worst case)
    into a friendly 4-band colour level, using this project's OWN
    configured battery thresholds (settings.json's "battery" section) -
    so the colour always lines up with the same percentages the rest of
    the system already treats as meaningful, not new unrelated numbers.

    GREEN  - at or above warning_threshold_percent: comfortable margin.
    YELLOW - below that, at or above return_home_threshold_percent:
             getting low, worth paying attention to.
    ORANGE - below that, at or above reserve_percent: should already be
             on the way home.
    RED    - below reserve_percent: at/below the safety reserve.
    """
    warning = battery_settings["warning_threshold_percent"]
    return_home = battery_settings["return_home_threshold_percent"]
    reserve = battery_settings["reserve_percent"]

    if remaining_percent >= warning:
        return "GREEN"
    elif remaining_percent >= return_home:
        return "YELLOW"
    elif remaining_percent >= reserve:
        return "ORANGE"
    else:
        return "RED"


def get_site_home_latlon(settings=None):
    """Return (latitude, longitude) of the configured weather/home site."""
    if settings is None:
        settings = load_settings()
    site = settings["weather"]
    return site["latitude"], site["longitude"]


def check_area_size(land_corners, settings=None):
    """
    Check a drawn area's real-world size against settings['mission']
    ['max_area_side_m'], BEFORE any mission planning or weather lookup is
    attempted.

    A shape drawn while zoomed far out on a map can look small on screen
    but actually span many kilometres - trying to plan a survey mission
    for that produces an unrealistic multi-day flight duration instead of
    a sensible early error, which is what this check prevents.

    Returns None if the area is within the allowed size, otherwise a
    human-readable error message string.
    """
    if settings is None:
        settings = load_settings()
    max_side_m = settings["mission"]["max_area_side_m"]
    width_m, height_m = bounding_box_span_m(land_corners)
    longest_side_m = max(width_m, height_m)
    if longest_side_m > max_side_m:
        return (
            f"This area is about {longest_side_m:.0f} m across, which is larger "
            f"than the configured maximum single-mission size of {max_side_m:.0f} m. "
            "Zoom in more on the map before drawing a smaller area."
        )
    return None


DEMO_CACHE_FILENAME = "weather_latest.json"
CUSTOM_AREA_CACHE_FILENAME = "weather_custom_area.json"


def get_weather_cache_path(is_custom_area):
    """
    Return the Path to the saved-forecast cache file to use.

    The fixed demo site and a custom drawn area each get their OWN cache
    file, so a live fetch for one never overwrites the other's saved
    forecast (weather.service.get_forecast saves to this path whenever a
    live fetch succeeds) - without this, testing a custom area in a
    different city/country would leave the demo mission's offline run
    reading a forecast for the wrong location.
    """
    filename = CUSTOM_AREA_CACHE_FILENAME if is_custom_area else DEMO_CACHE_FILENAME
    return Path(__file__).resolve().parent.parent / "data" / filename


MAX_RELIABLE_FORECAST_DAYS = 3


def check_planned_start_time(planned_start, now=None):
    """
    Check how far in the future a planned take-off time is, compared to
    'now'. This does NOT block anything - it is just a heads-up. Weather
    forecasts are known to get less accurate the further ahead they look,
    and this project's own live fetch (LIVE_FORECAST_DAYS) only asks for a
    few days of hourly data in the first place, so a time much further out
    than that may not even have any forecast data to use yet.

    Returns None if the planned time is soon enough to trust, otherwise a
    human-readable warning message reminding the person to re-check closer
    to the day and to always verify real conditions before flying.
    """
    if now is None:
        now = datetime.now()
    days_ahead = (planned_start - now).total_seconds() / 86400
    if days_ahead > MAX_RELIABLE_FORECAST_DAYS:
        return (
            f"Your planned flight time is about {days_ahead:.1f} days away. "
            f"Weather forecasts are only reliable up to about {MAX_RELIABLE_FORECAST_DAYS} days "
            "ahead - this result may be inaccurate, or the analysis may fail if no forecast data "
            "reaches that far yet. Always re-check the forecast again closer to your actual "
            "flight day, and double-check real conditions before flying the UAV."
        )
    return None


def run_mission_for_area(land_corners, settings=None, latitude=None, longitude=None, offline=True,
                          planned_start=None):
    """
    Run the full chain (mission plan -> weather forecast -> energy
    feasibility -> mission risk -> recovery decision) for an arbitrary
    inspection area, given as a list of (x, y) LOCAL METRE corners (not
    lat/lon - convert with dashboard.geo first).

    latitude/longitude: real-world location to fetch weather for. If not
    given, defaults to the configured example site (settings.json's
    weather section) - pass the drawn area's own location (see
    dashboard.geo.polygon_centroid_latlon) to get weather for where the
    area actually is.

    offline: True (the default) only reads the last saved forecast, no
    internet used. False tries a LIVE Open-Meteo fetch first, falling
    back to the saved forecast if the live fetch fails (see
    weather.service.get_forecast).

    planned_start: a datetime for the operator's own chosen take-off time
    (e.g. from a date/time picker). If not given, a take-off time is
    auto-picked from the start of the fetched forecast instead (used by
    the fixed demo mission, which has no "own" chosen time).

    Returns build_dashboard_summary()'s dict, or {"error": "..."} if no
    usable weather forecast could be obtained.
    """
    if settings is None:
        settings = load_settings()

    size_error = check_area_size(land_corners, settings)
    if size_error:
        return {"error": size_error}

    is_custom_area = latitude is not None or longitude is not None

    site = settings["weather"]
    if latitude is None:
        latitude = site["latitude"]
    if longitude is None:
        longitude = site["longitude"]
    cache = get_weather_cache_path(is_custom_area)

    try:
        forecast = get_forecast(
            latitude, longitude, cache,
            site["max_forecast_age_hours"], offline=offline, fetch=_fetch_with_margin,
        )
        rows = forecast["rows"]

        plan = plan_mission(land_corners)

        if planned_start is not None:
            start = planned_start
        else:
            start = datetime.fromisoformat(rows[10]["time"]) + timedelta(minutes=50)
        start_text = start.strftime("%Y-%m-%dT%H:%M")
        duration = plan["estimates"]["flight_time_min"] + 10  # ASSUMED +10 min buffer
        window = select_flight_window(rows, start_text, duration)
    except WeatherError as error:
        detail = ""
        if "duration" in locals() and "rows" in locals():
            detail = (
                f" (planned flight duration: {duration:.0f} min, take-off: {start_text}, "
                f"forecast covers {len(rows)} hours, last hour: {rows[-1]['time']})"
            )
        return {"error": f"Weather error: {error}{detail}"}

    wind_settings = settings["wind"]
    wind_result = planning_wind(
        window, plan["spacing"]["altitude_m"], wind_settings["limit_ms"],
        wind_settings["forecast_error_fraction"], wind_settings["forecast_error_min_ms"],
    )
    temperature = sum(row["temperature_c"] for row in window) / len(window)

    energy_result = assess_energy(
        plan, settings, wind_result["planning_speed_ms"], wind_result["from_deg"], temperature,
    )
    battery_color = battery_color_level(energy_result["remaining_worst_case_percent"], settings["battery"])

    risk_settings = settings["risk_assessment"]
    mission_risk_result = assess_mission_risk(energy_result, wind_result, risk_settings)

    recovery_result = recovery_decision(mission_risk_result, energy_result)

    return build_dashboard_summary(
        forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text,
        latitude=latitude, longitude=longitude, battery_color=battery_color,
    )


def run_demo_mission():
    """
    Run one example pre-flight mission (SIMULATED example land shape)
    through the full chain. See run_mission_for_area() for the general
    version used for a drawn area.
    """
    return run_mission_for_area(DEMO_LAND)
