"""Combining risk factors into one overall mission risk (Week 5 - complete).

Step A: energy. Step B: wind. Step C: perception (optional, landing only).
Step D: GPS/navigation, communication link, and sensor-uncertainty quality -
all SIMULATED (0-100 scores) since there is no real telemetry yet, and all
optional, since a full physical drone with these sensors does not exist yet
either. Any of gps_quality_percent, comms_quality_percent, or
sensor_quality_percent can be left out if that information isn't available
in a given situation (e.g. testing the engine without simulating every
input). combine_risk_levels() takes the worst of whatever factors ARE
given - it never assumes a missing factor is safe.
"""
from risk_assessment.energy_risk import energy_risk_level
from risk_assessment.perception_risk import perception_risk_level
from risk_assessment.risk_levels import combine_risk_levels
from risk_assessment.telemetry_risk import quality_risk_level
from risk_assessment.wind_risk import wind_risk_level


def assess_mission_risk(energy_result, wind_result, risk_settings, perception_result=None,
                         gps_quality_percent=None, comms_quality_percent=None,
                         sensor_quality_percent=None):
    """energy_result: from energy_prediction.feasibility.assess_energy().
    wind_result: from weather.flight_window.planning_wind().
    risk_settings: the "risk_assessment" section of settings.json.
    perception_result: from perception.landing_monitor.assess_descent(), or
    None if a landing is not yet under way.
    gps_quality_percent, comms_quality_percent, sensor_quality_percent:
    SIMULATED 0-100 scores (higher = better), or None if not available."""
    factor_levels = {
        "energy": energy_risk_level(energy_result),
        "wind": wind_risk_level(wind_result, risk_settings),
    }

    if perception_result is not None:
        factor_levels["perception"] = perception_risk_level(perception_result)
    if gps_quality_percent is not None:
        factor_levels["gps"] = quality_risk_level(gps_quality_percent, risk_settings)
    if comms_quality_percent is not None:
        factor_levels["comms"] = quality_risk_level(comms_quality_percent, risk_settings)
    if sensor_quality_percent is not None:
        factor_levels["sensors"] = quality_risk_level(sensor_quality_percent, risk_settings)

    return combine_risk_levels(factor_levels)


if __name__ == "__main__":
    # OFFLINE demo: SIMULATED examples (not a real flight, not real telemetry).
    risk_settings = {
        "wind_medium_fraction": 0.5, "wind_high_fraction": 0.8,
        "telemetry_critical_below": 50, "telemetry_high_below": 70, "telemetry_medium_below": 90,
    }
    good_energy = {"verdict": "FEASIBLE"}
    calm_wind = {"mean_wind_within_limit": True, "gusts_within_limit": True,
                 "planning_speed_ms": 2.0, "planning_gust_ms": 3.0, "wind_limit_ms": 8.0}

    print("SIMULATED examples (not a real flight, telemetry scores are placeholders)")

    everything_good = assess_mission_risk(
        good_energy, calm_wind, risk_settings,
        gps_quality_percent=95, comms_quality_percent=92, sensor_quality_percent=98,
    )
    print(f"  everything good               -> overall risk {everything_good['overall_risk']:<8} "
          f"(driven by: {', '.join(everything_good['driving_factors'])})")

    weak_gps = assess_mission_risk(
        good_energy, calm_wind, risk_settings,
        gps_quality_percent=60, comms_quality_percent=92, sensor_quality_percent=98,
    )
    print(f"  weak GPS fix                  -> overall risk {weak_gps['overall_risk']:<8} "
          f"(driven by: {', '.join(weak_gps['driving_factors'])})")

    lost_comms = assess_mission_risk(
        good_energy, calm_wind, risk_settings,
        gps_quality_percent=95, comms_quality_percent=20, sensor_quality_percent=98,
    )
    print(f"  comms link nearly lost         -> overall risk {lost_comms['overall_risk']:<8} "
          f"(driven by: {', '.join(lost_comms['driving_factors'])})")
