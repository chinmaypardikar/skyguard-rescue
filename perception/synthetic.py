"""SYNTHETIC test images made by code. They are NOT real photos.

They exist only so the perception code can be demonstrated and tested without a camera.
Passing a test on a synthetic image proves the code does what it should on that image;
it says NOTHING about how well it works on real ground. Real photos are needed for that.
"""

import cv2
import numpy as np


def make_demo_scene(width=640, height=480, seed=0):
    """A top-down scene: textured 'grass', one smooth flat area, and one dark box on it.

    Returns the image (BGR, uint8) and the boxes (x0, y0, x1, y1) of the smooth area and the box,
    so tests can check what the code finds against what was drawn.
    """
    if width < 100 or height < 100:
        raise ValueError("The demo scene must be at least 100 x 100 pixels")
    rng = np.random.default_rng(seed)

    # Textured background: green plus random noise, slightly blurred (looks like grass).
    base = np.array([60.0, 120.0, 70.0])
    noise = rng.normal(0.0, 30.0, (height, width, 3)).astype(np.float32)
    noise = cv2.GaussianBlur(noise, (0, 0), 0.8)
    image = base + noise

    # A smooth flat area (like pavement): constant grey with almost no noise.
    smooth_box = (int(width * 0.56), int(height * 0.21), int(width * 0.88), int(height * 0.63))
    x0, y0, x1, y1 = smooth_box
    image[y0:y1, x0:x1] = 150.0 + rng.normal(0.0, 1.5, (y1 - y0, x1 - x0, 3))

    # A dark box standing on the smooth area (like a parked car or a crate).
    obstacle_box = (int(width * 0.67), int(height * 0.33), int(width * 0.77), int(height * 0.50))
    ox0, oy0, ox1, oy1 = obstacle_box
    image[oy0:oy1, ox0:ox1] = (40.0, 40.0, 120.0)

    image = np.clip(image, 0, 255).astype(np.uint8)
    return {"image": image, "smooth_box": smooth_box, "obstacle_box": obstacle_box}


def make_flat_image(value, width=320, height=240):
    """A single flat grey level (0 to 255), for tests."""
    if not 0 <= value <= 255:
        raise ValueError(f"Grey value must be from 0 to 255, got {value}")
    return np.full((height, width, 3), value, dtype=np.uint8)


def make_noise_image(width=320, height=240, seed=0):
    """Random mid-grey noise: lots of detail everywhere, for tests."""
    rng = np.random.default_rng(seed)
    gray = rng.integers(60, 200, (height, width), dtype=np.uint8)
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)


def make_landing_scene(width=640, height=480, seed=1):
    """A bigger SYNTHETIC scene for landing-area and hazard testing:
    - textured grass background
    - a large smooth pavement area (a good place to land)
    - a dark solid crate sitting on the pavement (a hazard, used in Step C)
    - a small smooth patch, too small to land on by itself
    - a smooth-looking blue pond (must NOT be picked as a landing area)
    Returns the image plus the box (x0, y0, x1, y1) of each feature, so tests
    can check what the code finds against what was actually drawn."""
    if width < 200 or height < 200:
        raise ValueError("The landing scene must be at least 200 x 200 pixels")
    rng = np.random.default_rng(seed)

    base = np.array([60.0, 120.0, 70.0])
    noise = rng.normal(0.0, 30.0, (height, width, 3)).astype(np.float32)
    noise = cv2.GaussianBlur(noise, (0, 0), 0.8)
    image = base + noise

    # Large smooth pavement area - the best landing candidate.
    pavement_box = (int(width * 0.08), int(height * 0.55), int(width * 0.42), int(height * 0.95))
    x0, y0, x1, y1 = pavement_box
    pavement_patch = 150.0 + rng.normal(0.0, 1.5, (y1 - y0, x1 - x0, 3)).astype(np.float32)
    pavement_patch = cv2.GaussianBlur(pavement_patch, (0, 0), 1.2)
    image[y0:y1, x0:x1] = pavement_patch

    # A dark solid crate standing on the pavement - a hazard (Step C).
    crate_box = (int(width * 0.22), int(height * 0.68), int(width * 0.30), int(height * 0.80))
    cx0, cy0, cx1, cy1 = crate_box
    image[cy0:cy1, cx0:cx1] = (40.0, 40.0, 120.0)

    # A small smooth patch - too small on its own to land on.
    small_patch_box = (int(width * 0.60), int(height * 0.10), int(width * 0.70), int(height * 0.20))
    sx0, sy0, sx1, sy1 = small_patch_box
    small_patch = 150.0 + rng.normal(0.0, 1.5, (sy1 - sy0, sx1 - sx0, 3)).astype(np.float32)
    image[sy0:sy1, sx0:sx1] = cv2.GaussianBlur(small_patch, (0, 0), 1.2)

    # A smooth-looking blue pond - must be excluded by colour, not chosen to land on.
    pond_box = (int(width * 0.60), int(height * 0.55), int(width * 0.95), int(height * 0.90))
    px0, py0, px1, py1 = pond_box
    pond_patch = (180.0, 90.0, 40.0) + rng.normal(0.0, 1.5, (py1 - py0, px1 - px0, 3)).astype(np.float32)
    image[py0:py1, px0:px1] = cv2.GaussianBlur(pond_patch, (0, 0), 1.2)

    image = np.clip(image, 0, 255).astype(np.uint8)
    return {
        "image": image,
        "pavement_box": pavement_box,
        "crate_box": crate_box,
        "small_patch_box": small_patch_box,
        "pond_box": pond_box,
    }


def make_descent_sequence(target_xy, altitudes_m=(30, 20, 10), opacities=(0.0, 0.25, 0.6),
                           offset_m=0.9, real_size_m=0.6, seed=1):
    """A SYNTHETIC sequence of descent frames for testing the landing monitor
    (Step D). Each frame reuses the same landing scene, with one small dark
    object placed a fixed real-world distance (offset_m) from target_xy.

    The object's "opacity" (how dark/contrasty it looks against the ground)
    increases across the frames, simulating something that is too faint or
    too few pixels to be resolved reliably from higher up, but becomes
    clearly detectable once the drone is closer. This is a deliberate,
    labelled SIMPLIFICATION, not a real camera-zoom simulation: the
    background scene itself does not actually zoom in with altitude here.

    Returns a list of {"altitude_m": float, "image": ndarray}, one per
    altitude/opacity pair given (both tuples must be the same length).
    """
    from perception.landing_areas import ground_resolution_m_per_px

    if len(altitudes_m) != len(opacities):
        raise ValueError("altitudes_m and opacities must be the same length")

    base = make_landing_scene(seed=seed)["image"]
    tx, ty = target_xy
    frames = []

    for altitude_m, opacity in zip(altitudes_m, opacities):
        m_per_px = ground_resolution_m_per_px(altitude_m, camera_hfov_deg=70.0, image_width_px=base.shape[1])
        half_px = max(1, int(round((real_size_m / 2.0) / m_per_px)))
        offset_px = int(round(offset_m / m_per_px))

        cx, cy = tx + offset_px, ty
        image = base.copy().astype(np.float32)
        x0, y0 = max(0, cx - half_px), max(0, cy - half_px)
        x1, y1 = min(image.shape[1], cx + half_px), min(image.shape[0], cy + half_px)

        dark = np.array([20.0, 20.0, 20.0])
        region = image[y0:y1, x0:x1]
        image[y0:y1, x0:x1] = region * (1 - opacity) + dark * opacity
        image = np.clip(image, 0, 255).astype(np.uint8)

        frames.append({"altitude_m": altitude_m, "image": image})

    return frames
