"""Tools for describing the outline of an inspection area (a polygon).

Local coordinates in metres: x = east, y = north, origin = home point.
Corners must be listed in order around the edge (clockwise or counter-clockwise).
KNOWN LIMITATION: shapes whose edges cross each other are not supported yet.
"""

import math


def _check_corners(corners):
    """Refuse corner lists that cannot describe an area."""
    if len(corners) < 3:
        raise ValueError(f"A polygon needs at least 3 corners, got {len(corners)}")
    for corner in corners:
        if len(corner) != 2:
            raise ValueError(f"Each corner must be an (x, y) pair, got {corner}")


def polygon_area(corners):
    """Area in square metres, using the shoelace method."""
    _check_corners(corners)
    total = 0.0
    for i in range(len(corners)):
        x1, y1 = corners[i]
        # The next corner; the last corner connects back to the first one.
        x2, y2 = corners[(i + 1) % len(corners)]
        total = total + (x1 * y2 - x2 * y1)
    return abs(total) / 2


def polygon_summary(corners):
    """Return corners, area, perimeter and bounding box of the land."""
    _check_corners(corners)
    area = polygon_area(corners)
    if area < 1e-9:
        raise ValueError("The corners enclose no area (are they all on one line?)")

    perimeter = 0.0
    for i in range(len(corners)):
        x1, y1 = corners[i]
        x2, y2 = corners[(i + 1) % len(corners)]
        perimeter = perimeter + math.hypot(x2 - x1, y2 - y1)

    xs = [corner[0] for corner in corners]
    ys = [corner[1] for corner in corners]

    return {
        "corners": [(float(x), float(y)) for x, y in corners],
        "area_m2": area,
        "perimeter_m": perimeter,
        "bounding_box": {
            "min_x": float(min(xs)), "max_x": float(max(xs)),
            "min_y": float(min(ys)), "max_y": float(max(ys)),
        },
    }


def point_in_polygon(point, corners):
    """True if the point is inside the polygon (ray method).

    A point exactly on the boundary may give either answer; treat it as 'unsafe'.
    """
    _check_corners(corners)
    px, py = point
    inside = False
    for i in range(len(corners)):
        x1, y1 = corners[i]
        x2, y2 = corners[(i + 1) % len(corners)]
        # Does this edge cross the horizontal line at height py?
        if (y1 > py) != (y2 > py):
            # x position where the edge crosses that line
            x_cross = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
            # Crossing to the right of the point = one ray crossing: flip the answer.
            if px < x_cross:
                inside = not inside
    return inside


if __name__ == "__main__":
    # SIMULATED example land with 5 corners.
    land = [(0, 0), (120, 0), (140, 60), (70, 100), (0, 80)]
    summary = polygon_summary(land)
    box = summary["bounding_box"]

    print("Land corners (SIMULATED example, local metres):", summary["corners"])
    print(f"Area      : {summary['area_m2']} m²")
    print(f"Perimeter : {summary['perimeter_m']:.2f} m")
    print(f"Bounding box: x {box['min_x']} to {box['max_x']}, y {box['min_y']} to {box['max_y']}")
    for test_point in [(60, 40), (10, 10), (130, 90)]:
        print(f"Point {test_point} inside the land? {point_in_polygon(test_point, land)}")
