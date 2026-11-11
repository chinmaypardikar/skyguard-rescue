"""Downloads and checks wind forecasts from the Open-Meteo API.

Source: https://open-meteo.com  (forecast endpoint, hourly variables, wind in m/s).
A forecast is a MODEL PREDICTION, not a measurement. Real wind at the drone can differ.
Wind direction follows the weather convention: the direction the wind comes FROM,
in degrees (0 = from north, 90 = from east).
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE_URL = "https://api.open-meteo.com/v1/forecast"

HOURLY_VARIABLES = [
    "temperature_2m",
    "wind_speed_10m",
    "wind_speed_80m",
    "wind_direction_10m",
    "wind_direction_80m",
    "wind_gusts_10m",
]


class WeatherError(Exception):
    """Raised when weather data cannot be downloaded or is not usable."""


def build_params(latitude, longitude, forecast_days=1):
    """Build the settings we send to the API, after checking the inputs."""
    if not -90 <= latitude <= 90:
        raise ValueError(f"Latitude must be between -90 and 90, got {latitude}")
    if not -180 <= longitude <= 180:
        raise ValueError(f"Longitude must be between -180 and 180, got {longitude}")
    if forecast_days < 1 or forecast_days > 16:
        raise ValueError(f"Forecast days must be between 1 and 16, got {forecast_days}")

    return {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": ",".join(HOURLY_VARIABLES),
        "wind_speed_unit": "ms",        # metres per second
        "timezone": "auto",             # times in the local time of the location
        "forecast_days": forecast_days,
    }


def fetch_forecast(latitude, longitude, forecast_days=1, timeout_s=10):
    """Download the raw forecast. Raises WeatherError with a clear message on any failure."""
    params = build_params(latitude, longitude, forecast_days)
    try:
        response = requests.get(BASE_URL, params=params, timeout=timeout_s)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout:
        raise WeatherError(f"The weather server did not answer within {timeout_s} seconds")
    except requests.exceptions.ConnectionError:
        raise WeatherError("Could not connect to the weather server (is the internet on?)")
    except requests.exceptions.HTTPError as error:
        raise WeatherError(f"The weather server returned an error: {error}")
    except ValueError:
        raise WeatherError("The weather server sent a reply that is not valid JSON")


def parse_hourly(raw):
    """Turn the raw reply into a list of hourly dictionaries. Refuses incomplete data."""
    if "hourly" not in raw:
        raise WeatherError("The reply has no 'hourly' section")
    hourly = raw["hourly"]

    if "time" not in hourly:
        raise WeatherError("The reply has no 'time' list")
    times = hourly["time"]

    for name in HOURLY_VARIABLES:
        if name not in hourly:
            raise WeatherError(f"The reply is missing '{name}'")
        if len(hourly[name]) != len(times):
            raise WeatherError(f"'{name}' has a different length than the time list")
        if any(value is None for value in hourly[name]):
            raise WeatherError(f"'{name}' contains missing values")

    rows = []
    for i, time_text in enumerate(times):
        rows.append({
            "time": time_text,
            "temperature_c": hourly["temperature_2m"][i],
            "wind_speed_10m_ms": hourly["wind_speed_10m"][i],
            "wind_speed_80m_ms": hourly["wind_speed_80m"][i],
            "wind_from_10m_deg": hourly["wind_direction_10m"][i],
            "wind_from_80m_deg": hourly["wind_direction_80m"][i],
            "wind_gust_10m_ms": hourly["wind_gusts_10m"][i],
        })
    return rows


def save_forecast(raw, latitude, longitude, path):
    """Save the raw reply with a label, for the offline demonstration mode."""
    from app.day3_files import save_json

    save_json({
        "data_source": "OPEN-METEO FORECAST (downloaded, not a measurement)",
        "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "latitude": latitude,
        "longitude": longitude,
        "raw": raw,
    }, path)


if __name__ == "__main__":
    # Example location: Berlin. Replace with your flying site later.
    LATITUDE, LONGITUDE = 52.52, 13.41

    print(f"Downloading forecast for latitude {LATITUDE}, longitude {LONGITUDE} ...")
    try:
        raw = fetch_forecast(LATITUDE, LONGITUDE)
        rows = parse_hourly(raw)
    except WeatherError as error:
        print(f"WEATHER ERROR: {error}")
        raise SystemExit(1)

    print(f"Received {len(rows)} hourly values (forecast, not measurements). First 6 hours:")
    print("  time              wind10m  wind80m  from10m  gust10m  temp")
    for row in rows[:6]:
        print(
            f"  {row['time']}  {row['wind_speed_10m_ms']:>6.1f}   {row['wind_speed_80m_ms']:>6.1f}"
            f"   {row['wind_from_10m_deg']:>5.0f}   {row['wind_gust_10m_ms']:>6.1f}  {row['temperature_c']:>5.1f}"
        )

    save_path = Path(__file__).resolve().parent.parent / "data" / "weather_latest.json"
    save_forecast(raw, LATITUDE, LONGITUDE, save_path)
    print(f"Saved raw forecast to {save_path}")
