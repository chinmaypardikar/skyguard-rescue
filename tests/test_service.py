"""Tests for getting a forecast with offline fallback and data-age checks. No internet is used."""

from datetime import datetime, timedelta, timezone

import pytest

from app.day3_files import save_json
from tests.test_open_meteo import FIXTURE
from weather.open_meteo import WeatherError
from weather.service import forecast_age_hours, get_forecast

LAT, LON = 52.52, 13.41
SAVED_AT = datetime(2000, 1, 1, 10, 0, tzinfo=timezone.utc)


def write_cache(path, latitude=LAT, longitude=LON):
    # TEST DATA: a saved forecast with the invented fixture numbers.
    save_json({
        "data_source": "TEST FIXTURE",
        "downloaded_utc": SAVED_AT.isoformat(timespec="seconds"),
        "latitude": latitude,
        "longitude": longitude,
        "raw": FIXTURE,
    }, path)


def working_fetch(latitude, longitude):
    return FIXTURE


def broken_fetch(latitude, longitude):
    raise WeatherError("Could not connect to the weather server (is the internet on?)")


def forbidden_fetch(latitude, longitude):
    raise AssertionError("The internet must not be used in offline mode")


def test_live_download_is_used_and_saved(tmp_path):
    cache = tmp_path / "weather.json"
    result = get_forecast(LAT, LON, cache, 3, fetch=working_fetch)
    assert result["source"] == "LIVE"
    assert result["age_hours"] == 0.0
    assert result["usable_for_flight_decision"] is True
    assert len(result["rows"]) == 3
    assert cache.exists()


def test_fresh_saved_forecast_is_used_when_internet_fails(tmp_path):
    cache = tmp_path / "weather.json"
    write_cache(cache)
    now = SAVED_AT + timedelta(hours=1)
    result = get_forecast(LAT, LON, cache, 3, now=now, fetch=broken_fetch)
    assert result["source"] == "SAVED (offline)"
    assert result["age_hours"] == pytest.approx(1.0)
    assert result["usable_for_flight_decision"] is True
    assert any("Live download failed" in w for w in result["warnings"])


def test_old_saved_forecast_is_not_usable_for_a_decision(tmp_path):
    cache = tmp_path / "weather.json"
    write_cache(cache)
    now = SAVED_AT + timedelta(hours=5)
    result = get_forecast(LAT, LON, cache, 3, now=now, fetch=broken_fetch)
    assert result["usable_for_flight_decision"] is False
    assert any("NOT suitable" in w for w in result["warnings"])


def test_forecast_exactly_at_the_age_limit_is_still_usable(tmp_path):
    cache = tmp_path / "weather.json"
    write_cache(cache)
    exactly = get_forecast(LAT, LON, cache, 3, now=SAVED_AT + timedelta(hours=3), fetch=broken_fetch)
    assert exactly["usable_for_flight_decision"] is True
    just_over = get_forecast(LAT, LON, cache, 3, now=SAVED_AT + timedelta(hours=3, seconds=1), fetch=broken_fetch)
    assert just_over["usable_for_flight_decision"] is False


def test_offline_mode_never_uses_the_internet(tmp_path):
    cache = tmp_path / "weather.json"
    write_cache(cache)
    result = get_forecast(LAT, LON, cache, 3, offline=True,
                          now=SAVED_AT + timedelta(hours=1), fetch=forbidden_fetch)
    assert result["source"] == "SAVED (offline)"


def test_no_internet_and_no_saved_file_is_an_error(tmp_path):
    with pytest.raises(WeatherError):
        get_forecast(LAT, LON, tmp_path / "missing.json", 3, fetch=broken_fetch)


def test_saved_forecast_for_another_place_is_refused(tmp_path):
    cache = tmp_path / "weather.json"
    write_cache(cache, latitude=48.14, longitude=11.58)
    with pytest.raises(WeatherError):
        get_forecast(LAT, LON, cache, 3, now=SAVED_AT + timedelta(hours=1), fetch=broken_fetch)


def test_damaged_saved_file_is_refused(tmp_path):
    cache = tmp_path / "weather.json"
    cache.write_text("this is not json", encoding="utf-8")
    with pytest.raises(WeatherError):
        get_forecast(LAT, LON, cache, 3, fetch=broken_fetch)


def test_age_calculation():
    assert forecast_age_hours("2000-01-01T10:00:00+00:00", SAVED_AT + timedelta(minutes=90)) == pytest.approx(1.5)


def test_time_without_timezone_is_refused():
    with pytest.raises(WeatherError):
        forecast_age_hours("2000-01-01T10:00:00", SAVED_AT)


def test_download_time_in_the_future_is_refused():
    with pytest.raises(WeatherError):
        forecast_age_hours("2000-01-01T12:00:00+00:00", SAVED_AT)
