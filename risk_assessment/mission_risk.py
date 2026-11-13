"""Combining risk factors into one overall mission risk (Week 5).

Step A added the energy factor. Step B added the wind factor. Step C adds
the perception (landing-site safety) factor, which is OPTIONAL: it is only
known once a landing is actually under way (Step D's descent monitor needs
real camera frames), so it is left out entirely during pre-flight planning.
GPS/navigation quality, communication status and sensor uncertainty are
added as additional named factors in later Week 5 steps -
combine_risk_levels() underneath already supports any number of named
factors, so adding them later only means adding more dictionary entries
here, not changing the aggregation logic itself.
"""
from risk_assessment.energy_risk import energy_risk_level
from risk_assessment.perception_risk import perception_risk_level
from risk_assessment.risk_levels import combine_risk_levels
from risk_assessment.wind_risk import wind_risk_level


def assess_mission_risk(energy_result, wind_result, risk_settings, perception_result=None):
    """energy_result: from energy_prediction.feasibility.assess_energy().
    wind_result: from weather.flight_window.planning_wind().
    risk_settings: the "risk_assessment" section of settings.json.
    perception_result: from perception.landing_monitor.assess_descent(), or
    None if a landing is not yet under way (e.g. during pre-flight planning)."""
    factor_levels = {
        "energy": energy_risk_level(energy_result),
        "wind": wind_risk_level(wind_result, risk_settings),
    }
    if perception_result is not None:
        factor_levels["perception"] = perception_risk_level(perception_result)

    return combine_risk_levels(factor_levels)


if __name__ == "__main__":
    # OFFLINE demo: SIMULATED examples (not a real flight).
    risk_settings = {"wind_medium_fraction": 0.5, "wind_high_fraction": 0.8}

    good_energy = {"verdict": "FEASIBLE"}
    calm_wind = {"mean_wind_within_limit": True, "gusts_within_limit": True,
                 "planning_speed_ms": 2.0, "planning_gust_ms": 3.0, "wind_limit_ms": 8.0}

    print("SIMULATED examples (not a real flight)")

    pre_flight = assess_mission_risk(good_energy, calm_wind, risk_settings)
    print(f"  pre-flight (no perception data yet)     -> overall risk {pre_flight['overall_risk']:<8} "
          f"(driven by: {', '.join(pre_flight['driving_factors'])})")

    descending_clear = {"decision": "CONTINUE_DESCENT"}
    during_landing_ok = assess_mission_risk(good_energy, calm_wind, risk_settings, descending_clear)
    print(f"  during landing, site still clear        -> overall risk {during_landing_ok['overall_risk']:<8} "
          f"(driven by: {', '.join(during_landing_ok['driving_factors'])})")

    descending_abort = {"decision": "ABORT_LANDING"}
    during_landing_bad = assess_mission_risk(good_energy, calm_wind, risk_settings, descending_abort)
    print(f"  during landing, hazard overlap detected -> overall risk {during_landing_bad['overall_risk']:<8} "
          f"(driven by: {', '.join(during_landing_bad['driving_factors'])})")
