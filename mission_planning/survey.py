"""Camera footprint and survey line spacing.

All camera values here are ASSUMED learning values. Replace them with the datasheet
values of the real camera before trusting any coverage result.
Assumption: the camera's wide side points ACROSS the flight direction.
"""

import math


def camera_footprint(altitude_m, hfov_deg, vfov_deg):
    """Ground size in metres seen by a camera looking straight down."""
    if altitude_m <= 0:
        raise ValueError(f"Flight height must be above zero, got {altitude_m}")
    for name, fov in [("horizontal", hfov_deg), ("vertical", vfov_deg)]:
        if fov <= 0 or fov >= 180:
            raise ValueError(f"The {name} field of view must be between 0 and 180 degrees, got {fov}")

    return {
        "width_m": 2 * altitude_m * math.tan(math.radians(hfov_deg) / 2),
        "height_m": 2 * altitude_m * math.tan(math.radians(vfov_deg) / 2),
    }


def survey_spacing(altitude_m, hfov_deg, vfov_deg, side_overlap, forward_overlap):
    """Distance between survey lines and between photos, from the overlaps (0 to <1)."""
    for name, overlap in [("side", side_overlap), ("forward", forward_overlap)]:
        if overlap < 0 or overlap >= 1:
            raise ValueError(f"The {name} overlap must be from 0 up to (not including) 1, got {overlap}")

    footprint = camera_footprint(altitude_m, hfov_deg, vfov_deg)
    return {
        "altitude_m": float(altitude_m),
        "footprint_width_m": footprint["width_m"],
        "footprint_height_m": footprint["height_m"],
        "line_spacing_m": footprint["width_m"] * (1 - side_overlap),
        "photo_spacing_m": footprint["height_m"] * (1 - forward_overlap),
    }


if __name__ == "__main__":
    # ASSUMED camera and settings, for learning only.
    result = survey_spacing(
        altitude_m=30, hfov_deg=70, vfov_deg=55, side_overlap=0.6, forward_overlap=0.7
    )
    print(f"Camera footprint at {result['altitude_m']} m height (ASSUMED camera):")
    print(f"  Footprint width : {result['footprint_width_m']:.2f} m")
    print(f"  Footprint height: {result['footprint_height_m']:.2f} m")
    print(f"  Line spacing    : {result['line_spacing_m']:.2f} m  (60% side overlap)")
    print(f"  Photo spacing   : {result['photo_spacing_m']:.2f} m  (70% forward overlap)")
