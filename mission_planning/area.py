"""Describes a rectangular inspection area in local metres.

Local coordinates: the origin (0, 0) is the home / safe landing point,
x = metres east, y = metres north.
"""


def rectangle_area(width_m, height_m, max_side_m=500):
    """Return size, area and corners of a rectangle whose lower-left corner is (0, 0).

    max_side_m is a sanity limit (ASSUMED value). It will move into config/settings.json.
    """
    # Input validation: refuse sizes that cannot be a real inspection area.
    if width_m <= 0 or height_m <= 0:
        raise ValueError(f"Width and height must be above zero, got {width_m} x {height_m}")
    if width_m > max_side_m or height_m > max_side_m:
        raise ValueError(
            f"Area {width_m} x {height_m} m is larger than the {max_side_m} m sanity limit"
        )

    width = float(width_m)
    height = float(height_m)

    return {
        "width_m": width,
        "height_m": height,
        "area_m2": width * height,
        # Corners in order: lower-left, lower-right, upper-right, upper-left.
        "corners": [(0.0, 0.0), (width, 0.0), (width, height), (0.0, height)],
    }


if __name__ == "__main__":
    area = rectangle_area(120, 80)
    print("Inspection area (SIMULATED example, local metres from the home point):")
    print(f"  Size   : {area['width_m']} m x {area['height_m']} m")
    print(f"  Area   : {area['area_m2']} m²")
    print(f"  Corners: {area['corners']}")
