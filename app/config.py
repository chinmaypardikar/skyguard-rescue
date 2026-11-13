"""Loads and checks the project settings from config/settings.json."""

from pathlib import Path

from app.day3_files import load_json

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config" / "settings.json"

# Every section and value that must exist in the settings file.
REQUIRED_SETTINGS = {
    "battery": [
        "return_home_threshold_percent",
        "warning_threshold_percent",
        "reserve_percent",
        "capacity_mah",
        "cells",
        "nominal_cell_voltage_v",
        "health_factor",
    ],
    "wind": ["limit_ms", "forecast_error_fraction", "forecast_error_min_ms"],
    "weather": ["latitude", "longitude", "max_forecast_age_hours"],
    "perception": ["analysis_width_px", "min_brightness", "max_brightness", "min_contrast", "min_detail", "landing_zone_diameter_m", "smooth_texture_max", "dark_pixel_below", "bright_pixel_above", "water_blue_margin", "max_candidates", "hazard_contrast_threshold", "min_hazard_size_m", "hazard_safety_margin_m", "hazard_fill_ratio_min"],
    "risk_assessment": ["wind_medium_fraction", "wind_high_fraction", "telemetry_critical_below", "telemetry_high_below", "telemetry_medium_below"],
    "drone": ["mass_kg", "rotors", "prop_diameter_m", "hover_efficiency", "drag_area_m2", "climb_rate_ms", "descent_rate_ms", "max_airspeed_ms", "energy_model_error_fraction"],
    "mission": [
        "altitude_m",
        "camera_hfov_deg",
        "camera_vfov_deg",
        "side_overlap",
        "forward_overlap",
        "cruise_speed_ms",
        "max_area_side_m",
    ],
}


def load_settings(path=CONFIG_PATH):
    """Load the settings file and refuse it if anything is missing or inconsistent."""
    settings = load_json(path)

    for section, keys in REQUIRED_SETTINGS.items():
        if section not in settings:
            raise ValueError(f"Settings file is missing the section '{section}'")
        for key in keys:
            if key not in settings[section]:
                raise ValueError(f"Settings section '{section}' is missing '{key}'")

    battery = settings["battery"]
    if battery["return_home_threshold_percent"] >= battery["warning_threshold_percent"]:
        raise ValueError("Return-home threshold must be lower than the warning threshold")
    if settings["wind"]["limit_ms"] <= 0:
        raise ValueError("Wind limit must be greater than zero")

    mission = settings["mission"]
    if mission["cruise_speed_ms"] <= 0:
        raise ValueError("Cruise speed must be greater than zero")
    if mission["max_area_side_m"] <= 0:
        raise ValueError("Maximum area side must be greater than zero")

    return settings


if __name__ == "__main__":
    from app.day3_wind_stats import summarise_wind

    settings = load_settings()
    print("Loaded settings (ASSUMED values, not measured):")
    print(f"  Return-home threshold: {settings['battery']['return_home_threshold_percent']}%")
    print(f"  Warning threshold    : {settings['battery']['warning_threshold_percent']}%")
    print(f"  Reserve              : {settings['battery']['reserve_percent']}%")
    print(f"  Wind limit           : {settings['wind']['limit_ms']} m/s")

    simulated_wind = [3.2, 4.1, 5.0, 6.8, 7.5, 9.1, 8.4, 5.9]
    result = summarise_wind(simulated_wind, wind_limit=settings["wind"]["limit_ms"])
    print(f"Hours above limit (simulated wind): {result['above_limit']} of {result['count']}")
