"""Energy feasibility of a planned mission: remaining battery, reserve and a verdict.

verdict:
- FEASIBLE      : every leg is flyable AND, even with the assumed model error, the battery stays
                  above the reserve at the end of the mission.
- MARGINAL      : the expected energy is fine, but the assumed model error would eat into the reserve.
- NOT FEASIBLE  : a leg cannot be flown in this wind, or even the expected energy eats the reserve.

The energy-model error is an ASSUMPTION (the model is not calibrated yet). Replace it with the
measured prediction error from real flights. This is a rule-based verdict; the success percentage
from Monte Carlo simulation comes later.
"""

from energy_prediction.battery import reserve_energy_wh, usable_energy_wh
from energy_prediction.hover import air_density_kg_m3
from energy_prediction.mission_energy import predict_mission_energy

COLD_WARNING_C = 10.0    # ASSUMED: below this the real battery may give less than the health factor says


def assess_energy(plan, settings, wind_speed_ms, wind_from_deg, temperature_c=15.0):
    """Remaining battery energy and a feasibility verdict for a plan made by plan_mission()."""
    drone = settings["drone"]
    battery = settings["battery"]
    error = drone["energy_model_error_fraction"]
    if error < 0:
        raise ValueError(f"Energy model error cannot be negative, got {error}")

    density = air_density_kg_m3(temperature_c)
    prediction = predict_mission_energy(
        plan, drone, settings["mission"]["cruise_speed_ms"], wind_speed_ms, wind_from_deg, density
    )

    usable = usable_energy_wh(battery)
    reserve = reserve_energy_wh(battery)
    expected = prediction["total_energy_wh"]
    worst_case = expected * (1 + error)
    remaining_expected = usable - expected
    remaining_worst = usable - worst_case

    reasons = []
    warnings = []

    if not prediction["all_legs_flyable"]:
        reasons.append(
            f"Wind too strong: at least one leg needs more air speed than the drone's "
            f"maximum of {drone['max_airspeed_ms']} m/s."
        )

    if remaining_expected < reserve:
        reasons.append(
            f"Even the expected energy ({expected:.1f} Wh) leaves only {remaining_expected:.1f} Wh, "
            f"below the {reserve:.1f} Wh reserve."
        )
    elif remaining_worst < reserve:
        reasons.append(
            f"With the ASSUMED {error * 100:.0f}% model error, only {remaining_worst:.1f} Wh "
            f"would remain, below the {reserve:.1f} Wh reserve."
        )
    else:
        reasons.append(
            f"Even with the ASSUMED {error * 100:.0f}% model error, {remaining_worst:.1f} Wh "
            f"would remain, above the {reserve:.1f} Wh reserve."
        )

    if not prediction["all_legs_flyable"] or remaining_expected < reserve:
        verdict = "NOT FEASIBLE"
    elif remaining_worst < reserve:
        verdict = "MARGINAL"
    else:
        verdict = "FEASIBLE"

    if temperature_c < COLD_WARNING_C:
        warnings.append(
            f"Cold air ({temperature_c:.0f} C): the real battery may give less than the assumed "
            "health factor. The temperature effect on the battery is not modelled yet."
        )

    return {
        "verdict": verdict,
        "reasons": reasons,
        "warnings": warnings,
        "phases": prediction["phases"],
        "all_legs_flyable": prediction["all_legs_flyable"],
        "total_time_s": prediction["total_time_s"],
        "predicted_energy_wh": expected,
        "worst_case_energy_wh": worst_case,
        "usable_energy_wh": usable,
        "reserve_energy_wh": reserve,
        "remaining_expected_wh": remaining_expected,
        "remaining_worst_case_wh": remaining_worst,
        "remaining_expected_percent": remaining_expected / usable * 100,
        "remaining_worst_case_percent": remaining_worst / usable * 100,
    }


if __name__ == "__main__":
    from datetime import datetime, timedelta
    from pathlib import Path

    from app.config import load_settings
    from mission_planning.planner import plan_mission
    from weather.flight_window import planning_wind, select_flight_window
    from weather.open_meteo import WeatherError
    from weather.service import get_forecast

    settings = load_settings()
    site = settings["weather"]
    cache = Path(__file__).resolve().parent.parent / "data" / "weather_latest.json"

    # OFFLINE: uses the saved forecast. Run  python -m weather.service  to refresh it.
    try:
        forecast = get_forecast(site["latitude"], site["longitude"], cache,
                                site["max_forecast_age_hours"], offline=True)
    except WeatherError as error:
        print(f"WEATHER ERROR: {error}")
        raise SystemExit(1)
    rows = forecast["rows"]

    # SIMULATED example land.
    land = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]
    plan = plan_mission(land)

    start = datetime.fromisoformat(rows[10]["time"]) + timedelta(minutes=50)
    start_text = start.strftime("%Y-%m-%dT%H:%M")
    duration = plan["estimates"]["flight_time_min"] + 10      # ASSUMED +10 min buffer
    window = select_flight_window(rows, start_text, duration)
    wind_settings = settings["wind"]
    wind = planning_wind(window, plan["spacing"]["altitude_m"], wind_settings["limit_ms"],
                         wind_settings["forecast_error_fraction"], wind_settings["forecast_error_min_ms"])
    temperature = sum(row["temperature_c"] for row in window) / len(window)

    print("PRE-FLIGHT ENERGY CHECK (SIMULATED land, ASSUMED drone, real FORECAST weather)")
    print(f"Forecast : {forecast['source']}, {forecast['age_hours']:.1f} h old, "
          f"usable for a flight decision: {forecast['usable_for_flight_decision']}")
    for warning in forecast["warnings"]:
        print(f"  WARNING: {warning}")
    print(f"Take-off : {start_text} (forecast hours {', '.join(t[-5:] for t in wind['hours_used'])})")
    print(f"Wind     : planning wind {wind['planning_speed_ms']:.1f} m/s from {wind['from_deg']:.0f} deg, "
          f"air {temperature:.1f} C")

    result = assess_energy(plan, settings, wind["planning_speed_ms"], wind["from_deg"], temperature)
    print()
    print(f"Flight time          : {result['total_time_s'] / 60:.1f} min")
    print(f"Predicted energy     : {result['predicted_energy_wh']:.2f} Wh "
          f"(worst case {result['worst_case_energy_wh']:.2f} Wh)")
    print(f"Usable battery       : {result['usable_energy_wh']:.1f} Wh, reserve {result['reserve_energy_wh']:.2f} Wh")
    print(f"Remaining at landing : {result['remaining_expected_wh']:.1f} Wh = {result['remaining_expected_percent']:.0f}% expected, "
          f"{result['remaining_worst_case_percent']:.0f}% worst case")
    print(f"VERDICT              : {result['verdict']}")
    for reason in result["reasons"]:
        print(f"  Reason : {reason}")
    for warning in result["warnings"]:
        print(f"  WARNING: {warning}")

    print()
    print("WHAT IF THE BATTERY WERE SMALLER? (same mission and weather)")
    print("  capacity (mAh)   remaining (worst case)   verdict")
    for capacity in [5000, 1200, 950, 700]:
        smaller = dict(settings, battery=dict(settings["battery"], capacity_mah=capacity))
        what_if = assess_energy(plan, smaller, wind["planning_speed_ms"], wind["from_deg"], temperature)
        print(f"  {capacity:>14}   {what_if['remaining_worst_case_percent']:>20.0f}%   {what_if['verdict']}")
