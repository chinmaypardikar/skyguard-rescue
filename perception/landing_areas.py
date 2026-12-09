"""Finding candidate landing areas from a single downward-looking camera frame
(Week 4 Step B).

IMPORTANT LIMITATION: a normal RGB camera cannot measure depth or slope. This
code can only say "this patch of the picture looks flat-coloured, has little
texture, and isn't water-coloured" - not that the real ground there is level
or solid. It is a first filter, never a guarantee."""
import cv2
import numpy as np


def ground_resolution_m_per_px(altitude_m, camera_hfov_deg, image_width_px):
    """How many real-world metres one pixel covers, at the given altitude and
    horizontal field of view, for an image of this width."""
    if altitude_m <= 0:
        raise ValueError("altitude_m must be positive")
    if image_width_px <= 0:
        raise ValueError("image_width_px must be positive")
    hfov_rad = np.deg2rad(camera_hfov_deg)
    footprint_width_m = 2.0 * altitude_m * np.tan(hfov_rad / 2.0)
    return footprint_width_m / image_width_px


def smooth_area_mask(image, perception_settings):
    """A boolean mask: True where the ground looks smooth, evenly lit, and is
    not water-coloured. Combines texture, edges, brightness and colour."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32)

    # Texture: local average of the Laplacian's absolute value, in small tiles.
    lap = cv2.Laplacian(gray, cv2.CV_32F, ksize=3)
    lap_abs = np.abs(lap)
    texture = cv2.blur(lap_abs, (9, 9))
    texture_ok = texture <= perception_settings["smooth_texture_max"]

    # Edges: a smooth patch should have few strong edges running through it.
    edges = cv2.Canny(gray.astype(np.uint8), 50, 150)
    edge_density = cv2.blur(edges.astype(np.float32) / 255.0, (9, 9))
    edges_ok = edge_density <= 0.05

    # Brightness: not too dark (shadow) and not too bright (glare/overexposed).
    brightness_ok = (gray >= perception_settings["dark_pixel_below"]) & (
        gray <= perception_settings["bright_pixel_above"]
    )

    # Water colour: blue channel clearly dominant over green and red => likely water.
    b = image[:, :, 0].astype(np.int16)
    g = image[:, :, 1].astype(np.int16)
    r = image[:, :, 2].astype(np.int16)
    margin = perception_settings["water_blue_margin"]
    water_like = (b > g + margin) & (b > r + margin)
    not_water = ~water_like

    return texture_ok & edges_ok & brightness_ok & not_water


def find_landing_candidates(image, perception_settings, mission_settings):
    """Find up to max_candidates distinct, sufficiently large smooth spots.

    Returns a dict: usable, m_per_px, required_radius_px, smooth_fraction,
    smooth_mask, candidates (list of {x_px, y_px, clearance_px, clearance_m})."""
    height, width = image.shape[:2]
    m_per_px = ground_resolution_m_per_px(
        mission_settings["altitude_m"], mission_settings["camera_hfov_deg"], width
    )
    required_radius_px = (perception_settings["landing_zone_diameter_m"] / 2.0) / m_per_px

    smooth_mask = smooth_area_mask(image, perception_settings)
    smooth_fraction = float(smooth_mask.mean())

    working_mask = smooth_mask.astype(np.uint8)
    candidates = []
    max_candidates = perception_settings["max_candidates"]

    for _ in range(max_candidates):
        # Distance transform: for every smooth pixel, how far is the nearest
        # non-smooth pixel? The best candidate is the point furthest from any
        # obstacle/edge of the smooth area.
        dist = cv2.distanceTransform(working_mask.astype(np.uint8), cv2.DIST_L2, 5)
        max_val = float(dist.max())
        if max_val < required_radius_px:
            break
        y_px, x_px = np.unravel_index(np.argmax(dist), dist.shape)
        candidates.append({
            "x_px": int(x_px),
            "y_px": int(y_px),
            "clearance_px": max_val,
            "clearance_m": max_val * m_per_px,
        })
        # Blank out this candidate's footprint so the next search picks a
        # genuinely different spot, not the same area again.
        cv2.circle(working_mask, (int(x_px), int(y_px)), int(required_radius_px), 0, -1)

    return {
        "usable": len(candidates) > 0,
        "m_per_px": m_per_px,
        "required_radius_px": required_radius_px,
        "smooth_fraction": smooth_fraction,
        "smooth_mask": smooth_mask,
        "candidates": candidates,
    }


def draw_candidates(image, candidates, required_radius_px=None):
    out = image.copy()
    for c in candidates:
        radius = int(required_radius_px) if required_radius_px else int(c["clearance_px"])
        cv2.circle(out, (c["x_px"], c["y_px"]), radius, (0, 255, 0), 2)
        cv2.drawMarker(out, (c["x_px"], c["y_px"]), (0, 255, 0), cv2.MARKER_CROSS, 10, 2)
    return out


if __name__ == "__main__":
    import sys
    from pathlib import Path

    import cv2 as _cv2

    from app.config import load_settings
    from perception.image_basics import load_image
    from perception.synthetic import make_landing_scene

    settings = load_settings()

    if len(sys.argv) > 1:
        source = Path(sys.argv[1])
        image = load_image(source)
        label = f"your photo {source.name}"
        stem = source.stem
    else:
        scene = make_landing_scene()
        image = scene["image"]
        label = "SYNTHETIC landing scene (made by code, NOT a real photo)"
        stem = "synthetic_landing_scene"

    site = find_landing_candidates(image, settings["perception"], settings["mission"])
    print(f"Image: {label}")
    print(f"Ground resolution: {site['m_per_px']:.4f} m/pixel")
    print(f"Required landing radius: {site['required_radius_px']:.1f} px")
    print(f"Fraction of image that looks smooth: {site['smooth_fraction']:.1%}")
    print(f"Usable: {site['usable']}")
    for i, c in enumerate(site["candidates"], start=1):
        print(f"  candidate {i}: pixel ({c['x_px']},{c['y_px']}), clearance {c['clearance_m']:.2f} m")

    data_images = Path(__file__).resolve().parent.parent / "data" / "images"
    data_images.mkdir(parents=True, exist_ok=True)
    marked = draw_candidates(image, site["candidates"], site["required_radius_px"])
    out_path = data_images / f"{stem}_candidates.png"
    _cv2.imwrite(str(out_path), marked)
    print(f"Saved marked image to {out_path}")
