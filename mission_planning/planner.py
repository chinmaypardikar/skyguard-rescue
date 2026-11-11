"""Plans a complete survey mission from the corners of the land.

Input : land corners (local metres, home = (0, 0)) and the settings from config/settings.json.
Output: area, camera spacing, waypoints, route summary and rough estimates.

All estimates here are GEOMETRY ONLY. Wind, battery and take-off/landing are added by
the weather and energy modules later. Settings are ASSUMED until tested on the real drone.
"""

import math

from app.config import load_settings
from mission_planning.polygon import polygon_summary
from mission_planning.survey import survey_spacing
from mission_planning.waypoints import build_waypoints, route_summary


def plan_mission(corners, settings=None, home=(0.0, 0.0)):
    """Return a full mission plan dictionary for the given land corners."""
    if settings is None:
        settings = load_settings()
    mission = settings["mission"]

    # 1. Describe and check the land.
    land = polygon_summary(corners)
    box = land["bounding_box"]
    width = box["max_x"] - box["min_x"]
    height = box["max_y"] - box["min_y"]
    max_side = mission["max_area_side_m"]
    if width > max_side or height > max_side:
        raise ValueError(
            f"Area is {width:.0f} x {height:.0f} m, larger than the {max_side} m limit in the settings"
        )

    # 2. Camera coverage -> distance between survey lines.
    spacing = survey_spacing(
        mission["altitude_m"],
        mission["camera_hfov_deg"],
        mission["camera_vfov_deg"],
        mission["side_overlap"],
        mission["forward_overlap"],
    )

    # 3. Waypoints and route summary.
    waypoints = build_waypoints(corners, spacing["line_spacing_m"], home)
    route = route_summary(waypoints)

    # 4. Rough geometry-only estimates.
    flight_time_min = route["total_distance_m"] / mission["cruise_speed_ms"] / 60
    photos = math.ceil(route["survey_distance_m"] / spacing["photo_spacing_m"])

    return {
        "land": land,
        "spacing": spacing,
        "waypoints": waypoints,
        "route": route,
        "estimates": {
            "flight_time_min": flight_time_min,
            "photos_needed": photos,
            "note": "Geometry only: no wind, take-off, landing or battery effects yet.",
        },
    }


if __name__ == "__main__":
    from pathlib import Path

    from app.day3_files import save_json

    # SIMULATED example land.
    land = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]
    plan = plan_mission(land)

    print("MISSION PLAN (SIMULATED land, ASSUMED settings)")
    print(f"  Land area       : {plan['land']['area_m2']:.0f} m²")
    print(f"  Flight height   : {plan['spacing']['altitude_m']:.0f} m")
    print(f"  Line spacing    : {plan['spacing']['line_spacing_m']:.1f} m")
    print(f"  Waypoints       : {len(plan['waypoints'])}")
    print(f"  Survey distance : {plan['route']['survey_distance_m']:.0f} m")
    print(f"  Total distance  : {plan['route']['total_distance_m']:.0f} m")
    print(f"  Flight time     : {plan['estimates']['flight_time_min']:.1f} min (geometry only)")
    print(f"  Photos needed   : about {plan['estimates']['photos_needed']}")

    plan_file = Path(__file__).resolve().parent.parent / "data" / "day4_sample_plan.json"
    save_json({"data_source": "SIMULATED", "plan": plan}, plan_file)
    print(f"  Saved plan to   : {plan_file}")
