"""Combining risk factors into one overall mission risk (Week 5).

Step A added the energy factor. Step B adds the wind factor. Perception
(landing-site safety), GPS/navigation quality, communication status and
sensor uncertainty are added as additional named factors in later Week 5
steps - combine_risk_levels() underneath already supports any number of
named factors, so adding them later only means adding more dictionary
entries here, not changing the aggregation logic itself.
"""
from risk_assessment.energy_risk import energy_risk_level
from risk_assessment.risk_levels import combine_risk_levels
from risk_assessment.wind_risk import wind_risk_level


def assess_mission_risk(energy_result, wind_result, risk_settings):
    """energy_result: from energy_prediction.feasibility.assess_energy().
    wind_result: from weather.flight_window.planning_wind().
    risk_settings: the "risk_assessment" section of settings.json."""
    factor_levels = {
        "energy": energy_risk_level(energy_result),
        "wind": wind_risk_level(wind_result, risk_settings),
    }
    return combine_risk_levels(factor_levels)


if __name__ == "__main__":
    # OFFLINE demo: SIMULATED examples (not a real flight), showing how
    # energy and wind combine - including a case where wind alone drives
    # a high overall risk even though energy looks fine.
    risk_settings = {"wind_medium_fraction": 0.5, "wind_high_fraction": 0.8}

    examples = {
        "good energy, calm wind": (
            {"verdict": "FEASIBLE"},
            {"mean_wind_within_limit": True, "gusts_within_limit": True,
             "planning_speed_ms": 2.0, "planning_gust_ms": 3.0, "wind_limit_ms": 8.0},
        ),
        "good energy, wind near limit": (
            {"verdict": "FEASIBLE"},
            {"mean_wind_within_limit": True, "gusts_within_limit": True,
             "planning_speed_ms": 7.0, "planning_gust_ms": 7.5, "wind_limit_ms": 8.0},
        ),
        "marginal energy, wind over limit": (
            {"verdict": "MARGINAL"},
            {"mean_wind_within_limit": False, "gusts_within_limit": True,
             "planning_speed_ms": 9.0, "planning_gust_ms": 9.5, "wind_limit_ms": 8.0},
        ),
    }

    print("SIMULATED examples (not a real flight)")
    for label, (energy_result, wind_result) in examples.items():
        result = assess_mission_risk(energy_result, wind_result, risk_settings)
        print(f"  {label:<32} -> overall risk {result['overall_risk']:<8} "
              f"(driven by: {', '.join(result['driving_factors'])})")
