"""Monitoring a chosen landing target across a descent (Week 4 Step D).

WHY WE NEED THIS: Steps B and C check a SINGLE photo, as if the drone were
frozen at one altitude. A real descent is a sequence of photos taken as the
drone gets closer to the ground. Something that wasn't resolvable as a
hazard from higher up can become detectable once there are enough pixels
on it - so we need to keep re-checking the SAME chosen landing point as
altitude decreases, not just trust the one check made at the start.

MANDATORY SAFETY RULE: the overall decision is based on the WORST status
seen across every frame, never just the last one, and never an average.
A single HAZARD_OVERLAP frame anywhere in the sequence means ABORT_LANDING,
even if every other frame looked CLEAR. This matches the project's rule
that a favourable average must never override a mandatory safety flag.

This module only recommends a decision - CONTINUE_DESCENT, HOLD_AND_REASSESS,
or ABORT_LANDING. It never touches the motors or flight controller.
"""
from perception.hazard_check import assess_candidate_safety, find_all_hazards
from perception.landing_areas import ground_resolution_m_per_px

STATUS_SEVERITY = {"CLEAR": 0, "HAZARD_NEARBY": 1, "HAZARD_OVERLAP": 2}

DECISION_FOR_STATUS = {
    "CLEAR": "CONTINUE_DESCENT",
    "HAZARD_NEARBY": "HOLD_AND_REASSESS",
    "HAZARD_OVERLAP": "ABORT_LANDING",
}


def assess_descent(frames, target_xy, perception_settings, mission_settings):
    """Re-check one chosen landing point (target_xy, in pixels, assumed to
    be the same real-world ground point in every frame) across a sequence
    of descent frames.

    frames: a list of {"altitude_m": float, "image": ndarray}, in any
    order (ascending or descending altitude - the decision does not depend
    on order, only on the worst status seen).

    Returns {"per_frame": [...], "worst_status": str, "decision": str}.
    Each per_frame entry is {altitude_m, m_per_px, required_radius_px,
    status, closest_hazard_distance_m}.
    """
    if not frames:
        raise ValueError("frames must not be empty")

    per_frame = []
    worst_status = "CLEAR"

    for frame in frames:
        altitude_m = frame["altitude_m"]
        image = frame["image"]
        width = image.shape[1]

        m_per_px = ground_resolution_m_per_px(altitude_m, mission_settings["camera_hfov_deg"], width)
        required_radius_px = (perception_settings["landing_zone_diameter_m"] / 2.0) / m_per_px

        hazards = find_all_hazards(image, m_per_px, perception_settings)
        candidate = {"x_px": target_xy[0], "y_px": target_xy[1]}
        result = assess_candidate_safety(candidate, hazards, required_radius_px, m_per_px, perception_settings)

        per_frame.append({
            "altitude_m": altitude_m,
            "m_per_px": m_per_px,
            "required_radius_px": required_radius_px,
            "status": result["status"],
            "closest_hazard_distance_m": result["closest_hazard_distance_m"],
        })

        if STATUS_SEVERITY[result["status"]] > STATUS_SEVERITY[worst_status]:
            worst_status = result["status"]

    return {
        "per_frame": per_frame,
        "worst_status": worst_status,
        "decision": DECISION_FOR_STATUS[worst_status],
    }


if __name__ == "__main__":
    from pathlib import Path

    from app.config import load_settings
    from perception.synthetic import make_descent_sequence

    settings = load_settings()
    target_xy = (96, 309)

    frames = make_descent_sequence(target_xy)
    print("SYNTHETIC descent sequence (made by code, NOT real flight data)")
    result = assess_descent(frames, target_xy, settings["perception"], settings["mission"])

    for f in result["per_frame"]:
        print(f"  altitude {f['altitude_m']:>4.0f} m | required radius {f['required_radius_px']:>5.1f} px | "
              f"status {f['status']:<15} | closest hazard {f['closest_hazard_distance_m']}")

    print(f"Worst status seen: {result['worst_status']}")
    print(f"Decision: {result['decision']}")
