"""Hazard detection on a landing-area photo, and checking candidate landing
spots against those hazards (Week 4 Step C).

WHY WE NEED THIS: Step B (landing_areas.py) finds patches of ground that
LOOK smooth and evenly coloured. But a flat-looking patch can still have a
solid object sitting on it - a parked car, a crate, a person - that a plain
"is this flat and evenly lit" filter will not catch, because the object
itself can be smooth and evenly lit too. This module looks for objects that
stand out sharply from their surroundings (a strong local contrast edge all
around a blob) and checks whether any of them are close to, or overlapping,
a landing candidate.

LIMITATION: this still only works from a single 2D photo. It cannot tell
height, so a flat painted shape on the ground and a real waist-high crate
can look similar. It is a warning filter, not a guarantee of safety.
"""
import cv2
import numpy as np

# How big a local neighbourhood we compare each pixel against, in pixels.
WINDOW_PX = 7
NEIGHBOURHOOD_PX = 31


def hazard_mask(image, perception_settings):
    """A boolean mask: True where a pixel's local area looks very different
    from its wider surroundings - a sign of a distinct object standing out
    from the background, rather than a gradual change in ground texture."""
    blurred_small = cv2.blur(image.astype(np.float32), (WINDOW_PX, WINDOW_PX))
    blurred_wide = cv2.blur(image.astype(np.float32), (NEIGHBOURHOOD_PX, NEIGHBOURHOOD_PX))

    diff = blurred_small - blurred_wide
    contrast = np.linalg.norm(diff, axis=2)

    mask = (contrast > perception_settings["hazard_contrast_threshold"]).astype(np.uint8)

    # Remove tiny specks of noise (isolated pixels/small clusters) that are
    # not a real object, just leftover grain.
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    return mask.astype(bool)


def find_hazards(image, m_per_px, perception_settings):
    """Find distinct hazard objects in the image.

    Returns a list of {x_px, y_px, width_m, height_m, area_m2, box_px},
    sorted by area, largest first. Small specks and thin boundary-line
    artefacts (like the edge between two ground types) are filtered out."""
    if m_per_px <= 0:
        raise ValueError("m_per_px must be positive")

    mask = hazard_mask(image, perception_settings)
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        mask.astype(np.uint8), connectivity=8
    )

    min_size_px = perception_settings["min_hazard_size_m"] / m_per_px
    fill_ratio_min = perception_settings["hazard_fill_ratio_min"]

    hazards = []
    for label in range(1, num_labels):  # label 0 is the background
        x, y, w, h, area_px = stats[label]
        if w < min_size_px or h < min_size_px:
            continue
        # A thin outline (like a boundary between two ground types) fills
        # only a small fraction of its own bounding box. A solid object
        # fills most of it. This tells the two apart.
        fill_ratio = area_px / float(w * h)
        if fill_ratio < fill_ratio_min:
            continue

        cx, cy = centroids[label]
        hazards.append({
            "x_px": float(cx),
            "y_px": float(cy),
            "width_m": w * m_per_px,
            "height_m": h * m_per_px,
            "area_m2": area_px * (m_per_px ** 2),
            "box_px": (int(x), int(y), int(x + w), int(y + h)),
        })

    hazards.sort(key=lambda hz: hz["area_m2"], reverse=True)
    return hazards


def distance_to_candidate_m(hazard, candidate, required_radius_px, m_per_px):
    """Distance in metres from the edge of the hazard's box to the edge of
    the candidate's required landing circle. Negative means they overlap.

    IMPORTANT: this uses the candidate's REQUIRED landing radius (how big
    the landing zone actually needs to be), not how much clearance Step B
    happened to find there. Using the achieved clearance instead would be
    wrong - a candidate can have far more open space around it than it
    actually needs, which would make a real, distant hazard look like it
    overlaps when it does not."""
    if required_radius_px <= 0:
        raise ValueError("required_radius_px must be positive")

    bx0, by0, bx1, by1 = hazard["box_px"]
    cx, cy = candidate["x_px"], candidate["y_px"]

    # Nearest point on the hazard's box to the candidate's centre.
    nearest_x = min(max(cx, bx0), bx1)
    nearest_y = min(max(cy, by0), by1)

    dist_px = float(np.hypot(cx - nearest_x, cy - nearest_y))
    dist_px -= required_radius_px
    return dist_px * m_per_px


def assess_candidate_safety(candidate, hazards, required_radius_px, m_per_px, perception_settings):
    """Check one landing candidate against a list of hazards.

    Returns {status, closest_hazard_distance_m, safety_margin_m,
    hazards_within_margin}, where status is one of:
      CLEAR          - no hazard within the safety margin
      HAZARD_NEARBY  - a hazard is within the safety margin, but not overlapping
      HAZARD_OVERLAP - a hazard overlaps the required landing circle
    """
    safety_margin_m = perception_settings["hazard_safety_margin_m"]
    if safety_margin_m < 0:
        raise ValueError("hazard_safety_margin_m must not be negative")

    if not hazards:
        return {
            "status": "CLEAR",
            "closest_hazard_distance_m": None,
            "safety_margin_m": safety_margin_m,
            "hazards_within_margin": [],
        }

    distances = [
        (hz, distance_to_candidate_m(hz, candidate, required_radius_px, m_per_px))
        for hz in hazards
    ]
    distances.sort(key=lambda pair: pair[1])
    closest_hazard, closest_distance = distances[0]

    within_margin = [hz for hz, d in distances if d <= safety_margin_m]

    if closest_distance < 0:
        status = "HAZARD_OVERLAP"
    elif closest_distance <= safety_margin_m:
        status = "HAZARD_NEARBY"
    else:
        status = "CLEAR"

    return {
        "status": status,
        "closest_hazard_distance_m": closest_distance,
        "safety_margin_m": safety_margin_m,
        "hazards_within_margin": within_margin,
    }


def draw_hazards(image, hazards, m_per_px=None):
    out = image.copy()
    for hz in hazards:
        x0, y0, x1, y1 = hz["box_px"]
        cv2.rectangle(out, (x0, y0), (x1, y1), (0, 0, 255), 2)
        label = f"{hz['width_m']:.1f}x{hz['height_m']:.1f}m"
        cv2.putText(out, label, (x0, max(0, y0 - 6)), cv2.FONT_HERSHEY_SIMPLEX,
                    0.4, (0, 0, 255), 1, cv2.LINE_AA)
    return out


if __name__ == "__main__":
    import sys
    from pathlib import Path

    from app.config import load_settings
    from perception.image_basics import load_image
    from perception.landing_areas import find_landing_candidates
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
    print(f"Found {len(site['candidates'])} landing candidate(s).")

    hazards = find_hazards(image, site["m_per_px"], settings["perception"])
    print(f"Found {len(hazards)} hazard(s).")
    for hz in hazards:
        print(f"  hazard at ({hz['x_px']:.0f},{hz['y_px']:.0f}) size {hz['width_m']:.1f}x{hz['height_m']:.1f}m")

    for i, candidate in enumerate(site["candidates"], start=1):
        result = assess_candidate_safety(
            candidate, hazards, site["required_radius_px"], site["m_per_px"], settings["perception"]
        )
        print(f"Candidate {i} at ({candidate['x_px']},{candidate['y_px']}): {result['status']}"
              f" (closest hazard {result['closest_hazard_distance_m']})")

    data_images = Path(__file__).resolve().parent.parent / "data" / "images"
    data_images.mkdir(parents=True, exist_ok=True)
    marked = draw_hazards(image, hazards)
    out_path = data_images / f"{stem}_hazards.png"
    cv2.imwrite(str(out_path), marked)
    print(f"Saved marked image to {out_path}")


def person_hazards_from_landing_site(image, m_per_px, perception_settings):
    """
    Run the ML-based (HOG+SVM, pretrained) person detector from
    landing_site.py and convert any detections into hazard dicts in the
    same shape find_hazards() produces, so they slot straight into
    assess_candidate_safety() alongside the rule-based contrast hazards.

    Unlike find_hazards() (a hand-written contrast-edge rule), this uses
    a genuinely trained machine-learning classifier (an SVM trained on
    real pedestrian images, built into OpenCV) to recognise PEOPLE
    specifically - not just "something that contrasts with the
    background".
    """
    from perception.landing_site import assess_landing_zone

    min_confidence = perception_settings.get("ml_person_min_confidence", 0.0)
    result = assess_landing_zone(image, min_confidence=min_confidence)

    hazards = []
    for d in result.detections:
        x0, y0 = d.x, d.y
        w, h = d.width, d.height
        cx, cy = x0 + w / 2.0, y0 + h / 2.0
        hazards.append({
            "x_px": float(cx), "y_px": float(cy),
            "width_m": w * m_per_px, "height_m": h * m_per_px,
            "area_m2": (w * h) * (m_per_px ** 2),
            "box_px": (int(x0), int(y0), int(x0 + w), int(y0 + h)),
            "source": "ml_person_detector",
            "confidence": d.confidence,
        })
    return hazards


def find_all_hazards(image, m_per_px, perception_settings):
    """
    Combine the rule-based contrast hazards (find_hazards) with the
    ML-based person detections (person_hazards_from_landing_site), so a
    detected PERSON always counts as a landing hazard even on ground
    that looks perfectly smooth and uniform to the contrast filter.
    """
    geometric_hazards = find_hazards(image, m_per_px, perception_settings)
    person_hazards = person_hazards_from_landing_site(image, m_per_px, perception_settings)
    combined = geometric_hazards + person_hazards
    combined.sort(key=lambda hz: hz["area_m2"], reverse=True)
    return combined
