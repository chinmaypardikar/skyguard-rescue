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
            "capacity_mah": 5000,
            "cells": 4,
            "nominal_cell_voltage_v": 3.7,
            "health_factor": 0.9,
        },
        "wind": {"limit_ms": 8.0, "forecast_error_fraction": 0.25, "forecast_error_min_ms": 1.0},
        "weather": {"latitude": 52.52, "longitude": 13.41, "max_forecast_age_hours": 3},
        "perception": {"analysis_width_px": 640, "min_brightness": 50, "max_brightness": 200, "min_contrast": 15, "min_detail": 60, "landing_zone_diameter_m": 3.0, "smooth_texture_max": 6.0, "dark_pixel_below": 40, "bright_pixel_above": 235, "water_blue_margin": 15, "max_candidates": 3, "hazard_contrast_threshold": 25, "min_hazard_size_m": 0.8, "hazard_safety_margin_m": 1.0, "hazard_fill_ratio_min": 0.5},
        "drone": {"mass_kg": 1.4, "rotors": 4, "prop_diameter_m": 0.254, "hover_efficiency": 0.45, "drag_area_m2": 0.04, "climb_rate_ms": 2.0, "descent_rate_ms": 1.5, "max_airspeed_ms": 15.0, "energy_model_error_fraction": 0.3},
        "mission": {
            "altitude_m": 30,
            "camera_hfov_deg": 70,
            "camera_vfov_deg": 55,
            "side_overlap": 0.6,
            "forward_overlap": 0.7,
            "cruise_speed_ms": 5.0,
            "max_area_side_m": 500,
        },
        "risk_assessment": {"wind_medium_fraction": 0.5, "wind_high_fraction": 0.8, "telemetry_critical_below": 50, "telemetry_high_below": 70, "telemetry_medium_below": 90},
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


def test_missing_mission_section_is_rejected(tmp_path):
    settings = valid_settings()
    del settings["mission"]
    path = tmp_path / "settings.json"
    save_json(settings, path)
    with pytest.raises(ValueError):
        load_settings(path)


def test_zero_cruise_speed_is_rejected(tmp_path):
    settings = valid_settings()
    settings["mission"]["cruise_speed_ms"] = 0
    path = tmp_path / "settings.json"
    save_json(settings, path)
    with pytest.raises(ValueError):
        load_settings(path)
