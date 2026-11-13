"""Turning the Week 2 planning-wind result into a risk level (Week 5 Step B).

This is a DIFFERENT check from the energy module's "all legs flyable" check.
That one asks "can the drone's airspeed physically overcome the headwind on
each leg?" This one asks "how close is the forecast wind to our own general
safety limit (wind_limit_ms), regardless of whether the drone could still
technically fly in it?" Both matter, so both become separate risk factors.
"""


def wind_risk_level(wind_result, risk_settings):
    """wind_result: the dict returned by weather.flight_window.planning_wind().
    risk_settings: the "risk_assessment" section of settings.json, with
    wind_medium_fraction and wind_high_fraction (fractions of wind_limit_ms)."""
    medium_fraction = risk_settings["wind_medium_fraction"]
    high_fraction = risk_settings["wind_high_fraction"]
    if not 0 < medium_fraction < high_fraction <= 1:
        raise ValueError(
            f"wind_medium_fraction ({medium_fraction}) must be above 0 and below "
            f"wind_high_fraction ({high_fraction}), which must be at most 1"
        )

    if not wind_result["mean_wind_within_limit"] or not wind_result["gusts_within_limit"]:
        return "CRITICAL"

    limit = wind_result["wind_limit_ms"]
    speed_fraction = wind_result["planning_speed_ms"] / limit
    gust_fraction = wind_result["planning_gust_ms"] / limit
    worst_fraction = max(speed_fraction, gust_fraction)

    if worst_fraction >= high_fraction:
        return "HIGH"
    elif worst_fraction >= medium_fraction:
        return "MEDIUM"
    else:
        return "LOW"
