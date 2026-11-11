"""Tests for loading and checking the settings file."""

import pytest

from app.config import load_settings
from app.day3_files import save_json


def valid_settings():
    return {
        "battery": {
            "return_home_threshold_percent": 30,
            "warning_threshold_percent": 50,
            "reserve_percent": 10,
        },
        "wind": {"limit_ms": 8.0},
    }


def test_real_project_settings_file_loads():
    settings = load_settings()
    assert settings["wind"]["limit_ms"] > 0


def test_valid_settings_load(tmp_path):
    path = tmp_path / "settings.json"
    save_json(valid_settings(), path)
    assert load_settings(path)["battery"]["reserve_percent"] == 10


def test_missing_value_is_rejected(tmp_path):
    settings = valid_settings()
    del settings["wind"]["limit_ms"]
    path = tmp_path / "settings.json"
    save_json(settings, path)
    with pytest.raises(ValueError):
        load_settings(path)


def test_inconsistent_thresholds_are_rejected(tmp_path):
    settings = valid_settings()
    settings["battery"]["return_home_threshold_percent"] = 60   # above the warning level
    path = tmp_path / "settings.json"
    save_json(settings, path)
    with pytest.raises(ValueError):
        load_settings(path)
