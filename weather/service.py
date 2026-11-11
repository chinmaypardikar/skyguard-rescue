"""Gets a forecast: live if possible, otherwise the saved copy, with a clear data-age check.

A forecast that is too old must not be used for a go / no-go decision, because the weather
may have changed since it was downloaded.
"""

from datetime import datetime, timezone
from pathlib import Path

from app.day3_files import load_json
from weather.open_meteo import WeatherError, fetch_forecast, parse_hourly, save_forecast

# ASSUMED: a saved forecast for a place within this many degrees (about 1 km) is the same place.
LOCATION_TOLERANCE_DEG = 0.01


def load_saved_forecast(path):
    """Return the saved forecast file as a dictionary, or None if there is no file."""
    path = Path(path)
    if not path.exists():
        return None
    try:
        saved = load_json(path)
    except ValueError:
        raise WeatherError("The saved forecast file is damaged")
    for key in ["downloaded_utc", "latitude", "longitude", "raw"]:
        if key not in saved:
            raise WeatherError(f"The saved forecast file is missing '{key}'")
    return saved


def forecast_age_hours(downloaded_utc_text, now):
    """How many hours old a forecast is. 'now' must be a timezone-aware time."""
    downloaded = datetime.fromisoformat(downloaded_utc_text)
    if downloaded.tzinfo is None:
        raise WeatherError("The saved download time has no timezone, so its age is unknown")
    age = (now - downloaded).total_seconds() / 3600
    if age < -0.1:
        raise WeatherError("The saved forecast claims to be from the future (is the clock wrong?)")
    return max(age, 0.0)


def get_forecast(latitude, longitude, cache_path, max_age_hours,
                 offline=False, now=None, fetch=fetch_forecast):
    """Return hourly rows plus where they came from, how old they are and any warnings.

    offline=True never uses the internet. 'fetch' can be replaced in tests.
    """
    if now is None:
        now = datetime.now(timezone.utc)
    warnings = []

    # 1. Try the internet first, unless offline mode was requested.
    if not offline:
        try:
            raw = fetch(latitude, longitude)
            rows = parse_hourly(raw)
            save_forecast(raw, latitude, longitude, cache_path)
            return {
                "rows": rows,
                "source": "LIVE",
                "downloaded_utc": now.isoformat(timespec="seconds"),
                "age_hours": 0.0,
                "usable_for_flight_decision": True,
                "warnings": [],
            }
        except WeatherError as error:
            warnings.append(f"Live download failed: {error}")

    # 2. Fall back to the saved copy.
    saved = load_saved_forecast(cache_path)
    if saved is None:
        raise WeatherError("No live forecast and no saved forecast is available. " + " ".join(warnings))

    if (abs(saved["latitude"] - latitude) > LOCATION_TOLERANCE_DEG
            or abs(saved["longitude"] - longitude) > LOCATION_TOLERANCE_DEG):
        raise WeatherError("The saved forecast is for a different location")

    age = forecast_age_hours(saved["downloaded_utc"], now)
    rows = parse_hourly(saved["raw"])
    usable = age <= max_age_hours

    if usable:
        warnings.append(f"Using the SAVED forecast ({age:.1f} h old).")
    else:
        warnings.append(
            f"The SAVED forecast is {age:.1f} h old (limit {max_age_hours} h): "
            "NOT suitable for a flight decision."
        )

    return {
        "rows": rows,
        "source": "SAVED (offline)",
        "downloaded_utc": saved["downloaded_utc"],
        "age_hours": age,
        "usable_for_flight_decision": usable,
        "warnings": warnings,
    }


if __name__ == "__main__":
    import sys

    from app.config import load_settings

    settings = load_settings()
    site = settings["weather"]
    cache = Path(__file__).resolve().parent.parent / "data" / "weather_latest.json"
    offline_requested = "--offline" in sys.argv

    print(f"Site (ASSUMED example location): {site['latitude']}, {site['longitude']}")
    print("Mode:", "OFFLINE (no internet used)" if offline_requested else "LIVE, with saved fallback")
    try:
        result = get_forecast(
            site["latitude"], site["longitude"], cache, site["max_forecast_age_hours"],
            offline=offline_requested,
        )
    except WeatherError as error:
        print(f"WEATHER ERROR: {error}")
        raise SystemExit(1)

    print(f"Source            : {result['source']}")
    print(f"Downloaded (UTC)  : {result['downloaded_utc']}")
    print(f"Age               : {result['age_hours']:.1f} h  (limit {site['max_forecast_age_hours']} h)")
    print(f"Usable for flight decision: {result['usable_for_flight_decision']}")
    print(f"Hourly rows       : {len(result['rows'])}")
    for warning in result["warnings"]:
        print(f"WARNING: {warning}")
