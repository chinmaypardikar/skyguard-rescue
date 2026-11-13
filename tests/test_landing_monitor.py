"""Tests for the descent landing monitor (Week 4 Step D)."""
import numpy as np
import pytest

from perception.landing_monitor import assess_descent
from perception.synthetic import make_descent_sequence, make_flat_image
from tests.test_config import valid_settings


def settings():
    return valid_settings()


def test_descent_worsens_from_clear_to_overlap():
    s = settings()
    target_xy = (96, 309)
    frames = make_descent_sequence(target_xy)
    result = assess_descent(frames, target_xy, s["perception"], s["mission"])
    statuses = [f["status"] for f in result["per_frame"]]
    assert statuses == ["CLEAR", "HAZARD_NEARBY", "HAZARD_OVERLAP"]
    assert result["worst_status"] == "HAZARD_OVERLAP"
    assert result["decision"] == "ABORT_LANDING"


def test_decision_is_continue_when_every_frame_is_clear():
    s = settings()
    flat = make_flat_image(150, width=320, height=240)
    frames = [
        {"altitude_m": 30, "image": flat},
        {"altitude_m": 20, "image": flat},
        {"altitude_m": 10, "image": flat},
    ]
    result = assess_descent(frames, (160, 120), s["perception"], s["mission"])
    assert result["worst_status"] == "CLEAR"
    assert result["decision"] == "CONTINUE_DESCENT"


def test_decision_uses_worst_case_not_last_frame():
    """A hazard overlap early in the descent must still abort, even if a
    later frame looks clear. This is the mandatory-safety-first rule: we
    never let a later, better-looking frame erase an earlier danger."""
    s = settings()
    target_xy = (96, 309)
    # Build an explicit [overlap-looking frame, then clear frame] sequence.
    overlap_frame = make_descent_sequence(target_xy, altitudes_m=(10,), opacities=(0.6,))[0]
    clean_frame = {"altitude_m": 30, "image": make_flat_image(150, width=640, height=480)}
    frames = [overlap_frame, clean_frame]

    result = assess_descent(frames, target_xy, s["perception"], s["mission"])
    assert result["worst_status"] == "HAZARD_OVERLAP"
    assert result["decision"] == "ABORT_LANDING"
    assert result["per_frame"][-1]["status"] == "CLEAR"
    assert result["per_frame"][0]["status"] == "HAZARD_OVERLAP"


def test_decision_is_hold_when_worst_case_is_nearby_but_never_overlaps():
    s = settings()
    target_xy = (96, 309)
    frames = make_descent_sequence(target_xy, altitudes_m=(30, 20), opacities=(0.0, 0.25))
    result = assess_descent(frames, target_xy, s["perception"], s["mission"])
    assert result["worst_status"] == "HAZARD_NEARBY"
    assert result["decision"] == "HOLD_AND_REASSESS"


def test_required_radius_grows_as_altitude_decreases():
    s = settings()
    target_xy = (96, 309)
    frames = make_descent_sequence(target_xy)
    result = assess_descent(frames, target_xy, s["perception"], s["mission"])
    radii = [f["required_radius_px"] for f in result["per_frame"]]
    assert radii == sorted(radii)
    assert radii[0] < radii[-1]


def test_empty_frame_list_is_rejected():
    s = settings()
    with pytest.raises(ValueError):
        assess_descent([], (0, 0), s["perception"], s["mission"])


def test_a_single_frame_descent_still_works():
    s = settings()
    flat = make_flat_image(150, width=320, height=240)
    frames = [{"altitude_m": 15, "image": flat}]
    result = assess_descent(frames, (160, 120), s["perception"], s["mission"])
    assert len(result["per_frame"]) == 1
    assert result["decision"] == "CONTINUE_DESCENT"
