"""Energy for each phase of a planned mission: take-off, outbound, inspection, return, landing.

Physics baseline, built on the hover model:
- Take-off: climbing needs hover power plus the power that lifts the drone's weight upwards.
- Flying a leg: the drone keeps a steady GROUND speed. Its AIR speed depends on the wind, and the
  air drag on the drone must be balanced by tilting the thrust, which costs a little extra power.
- Landing: descending is counted at hover power (a safe, slightly pessimistic assumption).

All drone numbers are ASSUMED placeholders until the real drone is built and flown.
Wind is the same for the whole mission (one forecast value), as in the weather module.
"""

import math

from energy_prediction.hover import (
    GRAVITY_MS2,
    STANDARD_DENSITY,
    hover_power_w,
)
from weather.wind import wind_components

PHASE_NAMES = ["takeoff", "outbound", "inspection", "return", "landing"]


def forward_flight_power_w(drone, air_speed_ms, air_density=STANDARD_DENSITY):
    """Electrical power while flying at a steady AIR speed.

    Air drag pushes back on the drone, so the thrust must tilt forward to balance it.
    The thrust needed is the combination of weight and drag. We reuse the hover formula
    with an 'equivalent mass' whose weight equals that thrust.
    """
    if air_speed_ms < 0:
        raise ValueError(f"Air speed cannot be negative, got {air_speed_ms}")
    if drone["drag_area_m2"] <= 0:
        raise ValueError("Drag area must be above zero")
    weight = drone["mass_kg"] * GRAVITY_MS2
    drag = 0.5 * air_density * drone["drag_area_m2"] * air_speed_ms ** 2
    equivalent_mass = math.hypot(weight, drag) / GRAVITY_MS2
    return hover_power_w(dict(drone, mass_kg=equivalent_mass), air_density)


def climb_energy(drone, altitude_m, air_density=STANDARD_DENSITY):
    """Time and energy to climb straight up to the flight altitude."""
    if altitude_m <= 0:
        raise ValueError(f"Flight altitude must be above zero, got {altitude_m}")
    if drone["climb_rate_ms"] <= 0:
        raise ValueError("Climb rate must be above zero")
    time_s = altitude_m / drone["climb_rate_ms"]
    # Extra power to lift the weight upwards, divided by the overall efficiency.
    lifting_w = drone["mass_kg"] * GRAVITY_MS2 * drone["climb_rate_ms"] / drone["hover_efficiency"]
    power_w = hover_power_w(drone, air_density) + lifting_w
    return {"time_s": time_s, "energy_wh": power_w * time_s / 3600}


def descent_energy(drone, altitude_m, air_density=STANDARD_DENSITY):
    """Time and energy to descend and land, counted at hover power."""
    if altitude_m <= 0:
        raise ValueError(f"Flight altitude must be above zero, got {altitude_m}")
    if drone["descent_rate_ms"] <= 0:
        raise ValueError("Descent rate must be above zero")
    time_s = altitude_m / drone["descent_rate_ms"]
    return {"time_s": time_s, "energy_wh": hover_power_w(drone, air_density) * time_s / 3600}


def leg_energy(drone, leg, cruise_speed_ms, wind_u, wind_v, air_density=STANDARD_DENSITY):
    """Time, air speed, power and energy for one route leg flown at a steady ground speed.

    wind_u, wind_v = where the wind blows TO (east, north), in m/s.
    """
    if cruise_speed_ms <= 0:
        raise ValueError(f"Cruise speed must be above zero, got {cruise_speed_ms}")
    heading = math.radians(leg["heading_deg"])
    ground_east = cruise_speed_ms * math.sin(heading)
    ground_north = cruise_speed_ms * math.cos(heading)
    # Air speed = how fast the drone moves relative to the air around it.
    air_speed = math.hypot(ground_east - wind_u, ground_north - wind_v)

    power_w = forward_flight_power_w(drone, air_speed, air_density)
    time_s = leg["length_m"] / cruise_speed_ms
    return {
        "time_s": time_s,
        "air_speed_ms": air_speed,
        "power_w": power_w,
        "energy_wh": power_w * time_s / 3600,
        "feasible": air_speed <= drone["max_airspeed_ms"],
    }


def predict_mission_energy(plan, drone, cruise_speed_ms, wind_speed_ms, wind_from_deg,
                           air_density=STANDARD_DENSITY):
    """Energy and time per phase for a plan made by plan_mission().

    Phases: takeoff, outbound (home to the first survey point), inspection (everything between
    the first and the last survey point, including turns), return, landing.
    """
    if drone["max_airspeed_ms"] <= 0:
        raise ValueError("Maximum air speed must be above zero")
    altitude = plan["spacing"]["altitude_m"]
    waypoints = plan["waypoints"]
    wind_u, wind_v = wind_components(wind_speed_ms, wind_from_deg)

    phases = {name: {"time_s": 0.0, "energy_wh": 0.0} for name in PHASE_NAMES}
    phases["takeoff"] = climb_energy(drone, altitude, air_density)
    phases["landing"] = descent_energy(drone, altitude, air_density)

    infeasible_legs = []
    for leg in plan["route"]["legs"]:
        if leg["length_m"] <= 0:
            continue
        start = waypoints[leg["from_id"]]
        end = waypoints[leg["to_id"]]
        if start["type"] == "HOME":
            phase = "outbound"
        elif end["type"] == "RETURN":
            phase = "return"
        else:
            phase = "inspection"

        result = leg_energy(drone, leg, cruise_speed_ms, wind_u, wind_v, air_density)
        phases[phase]["time_s"] += result["time_s"]
        phases[phase]["energy_wh"] += result["energy_wh"]
        if not result["feasible"]:
            infeasible_legs.append((leg["from_id"], leg["to_id"], result["air_speed_ms"]))

    return {
        "phases": phases,
        "total_energy_wh": sum(p["energy_wh"] for p in phases.values()),
        "total_time_s": sum(p["time_s"] for p in phases.values()),
        "all_legs_flyable": len(infeasible_legs) == 0,
        "infeasible_legs": infeasible_legs,
    }


if __name__ == "__main__":
    from app.config import load_settings
    from energy_prediction.battery import usable_energy_wh
    from mission_planning.planner import plan_mission

    settings = load_settings()
    drone = settings["drone"]
    cruise = settings["mission"]["cruise_speed_ms"]
    usable = usable_energy_wh(settings["battery"])

    # SIMULATED example land.
    land = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]
    plan = plan_mission(land)

    calm = predict_mission_energy(plan, drone, cruise, 0.0, 0.0)
    print("MISSION ENERGY (SIMULATED land, ASSUMED drone, standard air, calm wind)")
    print(f"  Phase        time (s)   energy (Wh)")
    for name in PHASE_NAMES:
        phase = calm["phases"][name]
        print(f"  {name:<11} {phase['time_s']:>8.0f}   {phase['energy_wh']:>9.2f}")
    print(f"  {'TOTAL':<11} {calm['total_time_s']:>8.0f}   {calm['total_energy_wh']:>9.2f}")
    print(f"  = {calm['total_energy_wh'] / usable * 100:.1f}% of the usable battery ({usable:.1f} Wh)")

    print()
    print("EFFECT OF WIND (SIMULATED example winds, all from the east)")
    print("  wind (m/s)   energy (Wh)   vs calm   all legs flyable")
    for wind_speed in [0, 4, 8, 11]:
        result = predict_mission_energy(plan, drone, cruise, wind_speed, 90.0)
        change = (result["total_energy_wh"] / calm["total_energy_wh"] - 1) * 100
        print(f"  {wind_speed:>9}   {result['total_energy_wh']:>11.2f}   {change:>+6.1f}%   {result['all_legs_flyable']}")
