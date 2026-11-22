from dashboard.data import build_dashboard_summary


def _sample_inputs():
    forecast = {
        "source": "saved", "age_hours": 2.5, "rows": [],
        "usable_for_flight_decision": True, "warnings": [],
    }
    wind_result = {"planning_speed_ms": 6.2, "from_deg": 270.0}
    energy_result = {
        "verdict": "FEASIBLE",
        "reasons": ["Even with the ASSUMED 30% model error, 65.0 Wh would remain."],
        "remaining_worst_case_percent": 63.0,
    }
    mission_risk_result = {
        "overall_risk": "MEDIUM",
        "driving_factors": ["wind"],
        "factor_levels": {"energy": "LOW", "wind": "MEDIUM"},
    }
    recovery_result = {
        "decision": "REROUTE",
        "explanation": "Overall mission risk is MEDIUM; baseline policy recommends REROUTE.",
    }
    start_text = "2026-11-23T09:00"
    return forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text


def test_build_dashboard_summary_includes_all_expected_keys():
    result = build_dashboard_summary(*_sample_inputs())
    expected_keys = {
        "forecast_source", "forecast_age_hours", "forecast_usable", "forecast_warnings",
        "take_off_time", "wind_speed_ms",
        "wind_from_deg", "energy_verdict", "energy_reasons",
        "remaining_worst_case_percent", "energy_risk_level", "wind_risk_level",
        "overall_risk", "driving_factors", "decision", "explanation",
    }
    assert expected_keys.issubset(result.keys())


def test_build_dashboard_summary_forecast_usable_and_warnings_passed_through():
    result = build_dashboard_summary(*_sample_inputs())
    assert result["forecast_usable"] is True
    assert result["forecast_warnings"] == []


def test_build_dashboard_summary_stale_forecast_warning_passed_through():
    forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text = _sample_inputs()
    forecast = dict(forecast, usable_for_flight_decision=False, warnings=["Forecast is 260.6 h old."])
    result = build_dashboard_summary(
        forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text,
    )
    assert result["forecast_usable"] is False
    assert result["forecast_warnings"] == ["Forecast is 260.6 h old."]


def test_build_dashboard_summary_defaults_when_forecast_lacks_usability_fields():
    forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text = _sample_inputs()
    forecast = {"source": forecast["source"], "age_hours": forecast["age_hours"], "rows": []}
    result = build_dashboard_summary(
        forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text,
    )
    assert result["forecast_usable"] is True
    assert result["forecast_warnings"] == []


def test_build_dashboard_summary_wind_values():
    result = build_dashboard_summary(*_sample_inputs())
    assert result["wind_speed_ms"] == 6.2
    assert result["wind_from_deg"] == 270.0


def test_build_dashboard_summary_wind_gust_passed_through():
    forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text = _sample_inputs()
    wind_result = dict(wind_result, planning_gust_ms=9.1)
    result = build_dashboard_summary(
        forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text,
    )
    assert result["wind_gust_ms"] == 9.1


def test_build_dashboard_summary_wind_gust_defaults_to_none_when_missing():
    result = build_dashboard_summary(*_sample_inputs())
    assert result["wind_gust_ms"] is None


def test_build_dashboard_summary_energy_values():
    result = build_dashboard_summary(*_sample_inputs())
    assert result["energy_verdict"] == "FEASIBLE"
    assert result["remaining_worst_case_percent"] == 63.0


def test_build_dashboard_summary_factor_levels_pulled_from_mission_risk():
    result = build_dashboard_summary(*_sample_inputs())
    assert result["energy_risk_level"] == "LOW"
    assert result["wind_risk_level"] == "MEDIUM"


def test_build_dashboard_summary_overall_risk_and_driving_factors():
    result = build_dashboard_summary(*_sample_inputs())
    assert result["overall_risk"] == "MEDIUM"
    assert result["driving_factors"] == ["wind"]


def test_build_dashboard_summary_decision_and_explanation():
    result = build_dashboard_summary(*_sample_inputs())
    assert result["decision"] == "REROUTE"
    assert "MEDIUM" in result["explanation"]


def test_build_dashboard_summary_missing_factor_level_is_none():
    forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text = _sample_inputs()
    mission_risk_result = dict(mission_risk_result, factor_levels={"energy": "LOW"})
    result = build_dashboard_summary(
        forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text,
    )
    assert result["wind_risk_level"] is None


def _sample_plan():
    return {
        "land": {"corners": [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]},
        "waypoints": [
            {"id": 0, "type": "HOME", "x": 0.0, "y": 0.0, "line": None},
            {"id": 1, "type": "SURVEY", "x": 10.0, "y": 20.0, "line": 0},
            {"id": 2, "type": "SURVEY", "x": 100.0, "y": 20.0, "line": 0},
            {"id": 3, "type": "RETURN", "x": 0.0, "y": 0.0, "line": None},
        ],
        "route": {
            "legs": [
                {"from_id": 0, "to_id": 1, "length_m": 22.4, "heading_deg": 63.4},
                {"from_id": 1, "to_id": 2, "length_m": 90.0, "heading_deg": 90.0},
                {"from_id": 2, "to_id": 3, "length_m": 102.0, "heading_deg": 192.0},
            ],
        },
    }


def test_build_route_points_land_boundary_is_closed():
    from dashboard.data import build_route_points
    result = build_route_points(_sample_plan())
    assert result["land_boundary"][0] == result["land_boundary"][-1]
    assert len(result["land_boundary"]) == 6  # 5 corners + repeated first


def test_build_route_points_waypoints_have_xy_and_type():
    from dashboard.data import build_route_points
    result = build_route_points(_sample_plan())
    assert len(result["waypoints"]) == 4
    assert result["waypoints"][0] == {"x": 0.0, "y": 0.0, "type": "HOME"}
    assert result["waypoints"][3]["type"] == "RETURN"


def test_build_route_points_legs_connect_waypoint_coordinates():
    from dashboard.data import build_route_points
    result = build_route_points(_sample_plan())
    assert len(result["legs"]) == 3
    first_leg = result["legs"][0]
    assert first_leg == {"x1": 0.0, "y1": 0.0, "x2": 10.0, "y2": 20.0}
    last_leg = result["legs"][-1]
    assert last_leg == {"x1": 100.0, "y1": 20.0, "x2": 0.0, "y2": 0.0}


def test_get_site_home_latlon_reads_from_settings():
    from dashboard.data import get_site_home_latlon
    settings = {"weather": {"latitude": 52.52, "longitude": 13.405}}
    lat, lon = get_site_home_latlon(settings)
    assert lat == 52.52
    assert lon == 13.405


def test_run_mission_for_area_and_run_demo_mission_are_consistent():
    # Both functions exist and run_demo_mission is just run_mission_for_area
    # applied to DEMO_LAND - a smoke check that both are importable and
    # DEMO_LAND is a sensible polygon (at least 3 points).
    from dashboard.data import DEMO_LAND, run_demo_mission, run_mission_for_area
    assert len(DEMO_LAND) >= 3
    assert callable(run_mission_for_area)
    assert callable(run_demo_mission)


def _settings_with_max_side(max_area_side_m):
    return {"mission": {"max_area_side_m": max_area_side_m}}


def test_check_area_size_returns_none_for_a_small_area():
    from dashboard.data import check_area_size
    small_area = [(0, 0), (100, 0), (100, 100), (0, 100)]
    result = check_area_size(small_area, _settings_with_max_side(500))
    assert result is None


def test_check_area_size_returns_message_for_an_oversized_area():
    from dashboard.data import check_area_size
    huge_area = [(0, 0), (1_000_000, 0), (1_000_000, 1_000_000), (0, 1_000_000)]
    result = check_area_size(huge_area, _settings_with_max_side(500))
    assert result is not None
    assert "500" in result
    assert "1000000" in result.replace(",", "")


def test_check_area_size_uses_the_longest_side():
    from dashboard.data import check_area_size
    # 600 m wide, 10 m tall - still too big because of the 600 m side.
    long_thin_area = [(0, 0), (600, 0), (600, 10), (0, 10)]
    result = check_area_size(long_thin_area, _settings_with_max_side(500))
    assert result is not None


def test_get_weather_cache_path_for_demo_site_ends_with_weather_latest():
    from dashboard.data import get_weather_cache_path
    path = get_weather_cache_path(is_custom_area=False)
    assert path.name == "weather_latest.json"


def test_get_weather_cache_path_for_custom_area_ends_with_custom_area_file():
    from dashboard.data import get_weather_cache_path
    path = get_weather_cache_path(is_custom_area=True)
    assert path.name == "weather_custom_area.json"


def test_get_weather_cache_path_demo_and_custom_are_different_files():
    from dashboard.data import get_weather_cache_path
    demo_path = get_weather_cache_path(is_custom_area=False)
    custom_path = get_weather_cache_path(is_custom_area=True)
    assert demo_path != custom_path


def test_build_dashboard_summary_includes_location_when_given():
    forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text = _sample_inputs()
    result = build_dashboard_summary(
        forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text,
        latitude=51.4961, longitude=10.8089,
    )
    assert result["forecast_latitude"] == 51.4961
    assert result["forecast_longitude"] == 10.8089


def test_build_dashboard_summary_location_defaults_to_none():
    result = build_dashboard_summary(*_sample_inputs())
    assert result["forecast_latitude"] is None
    assert result["forecast_longitude"] is None


def test_check_planned_start_time_returns_none_for_a_time_soon():
    from datetime import datetime
    from dashboard.data import check_planned_start_time
    now = datetime(2026, 11, 22, 12, 0)
    planned_start = datetime(2026, 11, 23, 9, 0)  # under 1 day away
    assert check_planned_start_time(planned_start, now=now) is None


def test_check_planned_start_time_warns_for_a_time_far_ahead():
    from datetime import datetime
    from dashboard.data import check_planned_start_time
    now = datetime(2026, 11, 22, 12, 0)
    planned_start = datetime(2026, 12, 1, 9, 0)  # well over 3 days away
    result = check_planned_start_time(planned_start, now=now)
    assert result is not None
    assert "3 days" in result


def test_check_planned_start_time_boundary_at_exactly_three_days_is_fine():
    from datetime import datetime
    from dashboard.data import check_planned_start_time
    now = datetime(2026, 11, 22, 12, 0)
    planned_start = datetime(2026, 11, 25, 12, 0)  # exactly 3 days away
    assert check_planned_start_time(planned_start, now=now) is None


def _battery_settings(warning=50, return_home=30, reserve=10):
    return {
        "warning_threshold_percent": warning,
        "return_home_threshold_percent": return_home,
        "reserve_percent": reserve,
    }


def test_battery_color_level_green_at_or_above_warning_threshold():
    from dashboard.data import battery_color_level
    assert battery_color_level(87, _battery_settings()) == "GREEN"
    assert battery_color_level(50, _battery_settings()) == "GREEN"


def test_battery_color_level_yellow_between_return_home_and_warning():
    from dashboard.data import battery_color_level
    assert battery_color_level(49, _battery_settings()) == "YELLOW"
    assert battery_color_level(30, _battery_settings()) == "YELLOW"


def test_battery_color_level_orange_between_reserve_and_return_home():
    from dashboard.data import battery_color_level
    assert battery_color_level(29, _battery_settings()) == "ORANGE"
    assert battery_color_level(10, _battery_settings()) == "ORANGE"


def test_battery_color_level_red_below_reserve():
    from dashboard.data import battery_color_level
    assert battery_color_level(9, _battery_settings()) == "RED"
    assert battery_color_level(0, _battery_settings()) == "RED"


def test_build_dashboard_summary_includes_battery_color_and_wh_values():
    forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text = _sample_inputs()
    energy_result = dict(energy_result, remaining_worst_case_wh=57.8, reserve_energy_wh=6.7)
    result = build_dashboard_summary(
        forecast, wind_result, energy_result, mission_risk_result, recovery_result, start_text,
        battery_color="GREEN",
    )
    assert result["battery_color_level"] == "GREEN"
    assert result["remaining_worst_case_wh"] == 57.8
    assert result["reserve_energy_wh"] == 6.7
