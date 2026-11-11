"""Wind maths: wind at flight height, and headwind / crosswind for each leg of a route.

Conventions used everywhere in SKYGUARD:
- Wind direction = the direction the wind comes FROM, degrees (0 = from north, 90 = from east).
- Heading = the direction the drone is flying TO, compass degrees (0 = north, 90 = east).
- Wind vector (u, v) = where the air is MOVING TO: u = metres/second towards east,
  v = metres/second towards north.
- Headwind > 0 means the wind blows against the drone; a negative value is a tailwind.
"""

import math

LOW_LEVEL_M = 10      # height of the lower forecast level (Open-Meteo)
HIGH_LEVEL_M = 80     # height of the upper forecast level (Open-Meteo)


def wind_components(speed_ms, from_deg):
    """Convert 'speed and the direction it comes FROM' into (u east, v north)."""
    if speed_ms < 0:
        raise ValueError(f"Wind speed cannot be negative, got {speed_ms}")
    angle = math.radians(from_deg)
    return (-speed_ms * math.sin(angle), -speed_ms * math.cos(angle))


def components_to_wind(u, v):
    """Convert (u east, v north) back into (speed, direction it comes FROM)."""
    speed = math.hypot(u, v)
    if speed < 1e-9:
        return (0.0, 0.0)
    return (speed, math.degrees(math.atan2(-u, -v)) % 360)


def wind_at_height(row, height_m):
    """Estimate wind at the flight height from the 10 m and 80 m forecast values.

    ASSUMPTION: wind changes in a straight line between the two forecast levels.
    Heights outside 10 to 80 m are refused, because guessing beyond the forecast is unsafe.
    """
    if height_m < LOW_LEVEL_M or height_m > HIGH_LEVEL_M:
        raise ValueError(
            f"Height must be between {LOW_LEVEL_M} and {HIGH_LEVEL_M} m, got {height_m}"
        )
    fraction = (height_m - LOW_LEVEL_M) / (HIGH_LEVEL_M - LOW_LEVEL_M)

    # Blend the WIND VECTORS, not the angles (angles break at 359 -> 1 degrees).
    u_low, v_low = wind_components(row["wind_speed_10m_ms"], row["wind_from_10m_deg"])
    u_high, v_high = wind_components(row["wind_speed_80m_ms"], row["wind_from_80m_deg"])
    u = u_low + (u_high - u_low) * fraction
    v = v_low + (v_high - v_low) * fraction

    speed, from_deg = components_to_wind(u, v)
    return {"height_m": float(height_m), "speed_ms": speed, "from_deg": from_deg}


def leg_wind(heading_deg, wind_speed_ms, wind_from_deg):
    """Headwind and crosswind for a drone flying on the given heading."""
    u, v = wind_components(wind_speed_ms, wind_from_deg)
    heading = math.radians(heading_deg)
    travel_east, travel_north = math.sin(heading), math.cos(heading)        # direction of flight
    right_east, right_north = math.cos(heading), -math.sin(heading)         # to the drone's right

    along = u * travel_east + v * travel_north      # wind pushing along the flight direction
    side = u * right_east + v * right_north         # wind pushing to the drone's right
    return {"headwind_ms": -along, "crosswind_ms": abs(side)}


def route_wind_analysis(legs, wind_speed_ms, wind_from_deg):
    """Headwind and crosswind for every leg, plus summary values.

    legs = the 'legs' list from route_summary(). Legs of zero length are skipped.
    """
    analysed = []
    weighted_headwind = 0.0
    total_length = 0.0
    for leg in legs:
        if leg["length_m"] <= 0:
            continue
        wind = leg_wind(leg["heading_deg"], wind_speed_ms, wind_from_deg)
        analysed.append({**leg, **wind})
        weighted_headwind += wind["headwind_ms"] * leg["length_m"]
        total_length += leg["length_m"]

    if not analysed:
        raise ValueError("The route has no legs with a length above zero")

    return {
        "legs": analysed,
        "max_headwind_ms": max(0.0, max(leg["headwind_ms"] for leg in analysed)),
        "max_tailwind_ms": max(0.0, -min(leg["headwind_ms"] for leg in analysed)),
        "max_crosswind_ms": max(leg["crosswind_ms"] for leg in analysed),
        "mean_headwind_ms": weighted_headwind / total_length,
    }


if __name__ == "__main__":
    from pathlib import Path

    from app.day3_files import load_json
    from mission_planning.planner import plan_mission
    from weather.open_meteo import parse_hourly

    # OFFLINE MODE: read the forecast saved earlier. No internet is needed here.
    saved = load_json(Path(__file__).resolve().parent.parent / "data" / "weather_latest.json")
    rows = parse_hourly(saved["raw"])
    row = rows[10]                                   # the 11th hour of the forecast day

    # SIMULATED example land, planned with the settings from config/settings.json.
    land = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]
    plan = plan_mission(land)
    height = plan["spacing"]["altitude_m"]
    wind = wind_at_height(row, height)

    print(f"Data: {saved['data_source']}, downloaded {saved['downloaded_utc']}")
    print(f"Forecast hour : {row['time']}")
    print(f"Wind 10 m     : {row['wind_speed_10m_ms']:.1f} m/s from {row['wind_from_10m_deg']:.0f} deg")
    print(f"Wind 80 m     : {row['wind_speed_80m_ms']:.1f} m/s from {row['wind_from_80m_deg']:.0f} deg")
    print(f"Wind {height:.0f} m (estimated): {wind['speed_ms']:.1f} m/s from {wind['from_deg']:.0f} deg")

    analysis = route_wind_analysis(plan["route"]["legs"], wind["speed_ms"], wind["from_deg"])
    print()
    print("Leg  heading  length  headwind  crosswind   (headwind < 0 means tailwind)")
    for leg in analysis["legs"]:
        print(
            f"{leg['from_id']:>2}->{leg['to_id']:<2} {leg['heading_deg']:>5.0f}  {leg['length_m']:>6.1f}"
            f"  {leg['headwind_ms']:>7.1f}  {leg['crosswind_ms']:>8.1f}"
        )
    print()
    print(f"Strongest headwind : {analysis['max_headwind_ms']:.1f} m/s")
    print(f"Strongest tailwind : {analysis['max_tailwind_ms']:.1f} m/s")
    print(f"Strongest crosswind: {analysis['max_crosswind_ms']:.1f} m/s")
    print(f"Average headwind over the route: {analysis['mean_headwind_ms']:.2f} m/s")
