"""Generates a lawnmower (back-and-forth) survey route inside any land polygon.

Local coordinates in metres: x = east, y = north, origin (0, 0) = home point.
Heading = compass bearing in degrees: 0 = north, 90 = east, 180 = south, 270 = west.

KNOWN LIMITATIONS (planned for later):
- Survey lines run east-west only. A choosable direction comes later.
- Shapes where one survey line would be split into several pieces (for example a
  U-shaped field) are REFUSED, because flying straight across the gap could leave the land.
- Survey lines end exactly on the boundary. A safety margin comes later.
- The route starts at the lowest survey line, not necessarily the one nearest to home.
"""

import math

from mission_planning.polygon import polygon_summary


def survey_lines(corners, line_spacing_m):
    """Return east-west survey lines as a list of (y, x_start, x_end), bottom to top."""
    if line_spacing_m <= 0:
        raise ValueError(f"Line spacing must be above zero, got {line_spacing_m}")

    summary = polygon_summary(corners)          # also validates the corners
    box = summary["bounding_box"]
    corners = summary["corners"]

    lines = []
    # The first line is half a spacing above the bottom edge, so the strips cover the edges.
    y = box["min_y"] + line_spacing_m / 2
    while y < box["max_y"]:
        # Find where this horizontal line crosses the edges of the land.
        crossings = []
        for i in range(len(corners)):
            x1, y1 = corners[i]
            x2, y2 = corners[(i + 1) % len(corners)]
            if (y1 > y) != (y2 > y):
                crossings.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        crossings.sort()

        if len(crossings) > 2:
            raise ValueError(
                "This shape would split a survey line into several pieces "
                "(concave shape). Not supported yet."
            )
        if len(crossings) == 2:
            lines.append((y, crossings[0], crossings[1]))
        y = y + line_spacing_m

    if not lines:
        raise ValueError("The area is too small for even one survey line at this spacing")
    return lines


def build_waypoints(corners, line_spacing_m, home=(0.0, 0.0)):
    """Home -> survey lines (back and forth) -> home. Returns a list of waypoint dictionaries."""
    lines = survey_lines(corners, line_spacing_m)

    # Each point is (type, x, y, line number). Home and return belong to no line (None).
    points = [("HOME", home[0], home[1], None)]
    for index, (y, x_start, x_end) in enumerate(lines):
        if index % 2 == 0:                       # even lines: west to east
            points.append(("SURVEY", x_start, y, index))
            points.append(("SURVEY", x_end, y, index))
        else:                                    # odd lines: east to west
            points.append(("SURVEY", x_end, y, index))
            points.append(("SURVEY", x_start, y, index))
    points.append(("RETURN", home[0], home[1], None))

    return [
        {"id": number, "type": kind, "x": float(x), "y": float(y), "line": line}
        for number, (kind, x, y, line) in enumerate(points)
    ]


def route_summary(waypoints):
    """Length and compass heading of every leg, plus totals."""
    if len(waypoints) < 2:
        raise ValueError("A route needs at least 2 waypoints")

    legs = []
    total = 0.0
    survey_distance = 0.0
    for i in range(len(waypoints) - 1):
        a, b = waypoints[i], waypoints[i + 1]
        dx, dy = b["x"] - a["x"], b["y"] - a["y"]
        length = math.hypot(dx, dy)
        heading = math.degrees(math.atan2(dx, dy)) % 360
        legs.append({"from_id": a["id"], "to_id": b["id"],
                     "length_m": length, "heading_deg": heading})
        total = total + length
        # A leg counts as "survey" only if both ends are on the same survey line.
        if a["line"] is not None and a["line"] == b["line"]:
            survey_distance = survey_distance + length

    return {
        "legs": legs,
        "legs_count": len(legs),
        "total_distance_m": total,
        "survey_distance_m": survey_distance,
        "transit_distance_m": total - survey_distance,
    }


if __name__ == "__main__":
    from pathlib import Path

    from app.day3_files import save_json

    # SIMULATED example land and ASSUMED line spacing (from Step C: 16.8 m).
    land = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]
    waypoints = build_waypoints(land, line_spacing_m=16.8)
    summary = route_summary(waypoints)

    print("Route for the example land (SIMULATED, local metres):")
    for wp in waypoints:
        print(f"  {wp['id']:>2} {wp['type']:<6} x={wp['x']:>6.1f}  y={wp['y']:>5.1f}")
    print(f"Legs            : {summary['legs_count']}")
    print(f"Survey distance : {summary['survey_distance_m']:.1f} m")
    print(f"Transit distance: {summary['transit_distance_m']:.1f} m  (home legs and turns between lines)")
    print(f"Total distance  : {summary['total_distance_m']:.1f} m")
    first = summary["legs"][1]
    print(f"Leg 2 heading   : {first['heading_deg']:.0f} degrees (90 = east)")

    route_file = Path(__file__).resolve().parent.parent / "data" / "day4_sample_route.json"
    save_json({"data_source": "SIMULATED", "waypoints": waypoints, "summary": summary}, route_file)
    print(f"Saved route to  : {route_file}")
