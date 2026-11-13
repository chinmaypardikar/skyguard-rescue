"""Tests for hazard detection and the candidate safety check (Week 4 Step C)."""
import numpy as np
import pytest

from perception.hazard_check import (
    assess_candidate_safety,
    distance_to_candidate_m,
    find_hazards,
)
from perception.landing_areas import find_landing_candidates
from perception.synthetic import make_flat_image, make_landing_scene
from tests.test_config import valid_settings


def settings():
    return valid_settings()


def scene():
    return make_landing_scene()


def inside(box, point, margin=0):
    x0, y0, x1, y1 = box
    x, y = point
    return (x0 - margin) <= x <= (x1 + margin) and (y0 - margin) <= y <= (y1 + margin)


def site_and_hazards():
    s = settings()
    sc = scene()
    site = find_landing_candidates(sc["image"], s["perception"], s["mission"])
    hazards = find_hazards(sc["image"], site["m_per_px"], s["perception"])
    return sc, s, site, hazards


def test_the_crate_is_found_as_a_hazard():
    sc, s, site, hazards = site_and_hazards()
    assert len(hazards) >= 1
    assert any(inside(sc["crate_box"], (hz["x_px"], hz["y_px"]), margin=5) for hz in hazards)


def test_pavement_grass_boundary_alone_is_not_flagged_as_a_large_hazard():
    sc, s, site, hazards = site_and_hazards()
    px0, py0, px1, py1 = sc["pavement_box"]
    pavement_w_m = (px1 - px0) * site["m_per_px"]
    for hz in hazards:
        assert hz["width_m"] < pavement_w_m * 0.9


def test_every_good_candidate_from_step_b_is_clear_of_the_crate():
    sc, s, site, hazards = site_and_hazards()
    assert site["usable"]
    for candidate in site["candidates"]:
        result = assess_candidate_safety(
            candidate, hazards, site["required_radius_px"], site["m_per_px"], s["perception"]
        )
        assert result["status"] == "CLEAR"


def test_a_hazard_outside_the_margin_gives_clear():
    hazard = {"box_px": (100, 100, 120, 120)}
    candidate = {"x_px": 300, "y_px": 300}
    result = assess_candidate_safety(
        candidate, [hazard], required_radius_px=22.85, m_per_px=0.0656,
        perception_settings={"hazard_safety_margin_m": 1.0},
    )
    assert result["status"] == "CLEAR"


def test_a_hazard_inside_the_margin_but_not_overlapping_is_nearby():
    hazard = {"box_px": (100, 100, 120, 120)}
    candidate = {"x_px": 141, "y_px": 141}
    result = assess_candidate_safety(
        candidate, [hazard], required_radius_px=22.85, m_per_px=0.0656,
        perception_settings={"hazard_safety_margin_m": 1.0},
    )
    assert result["status"] == "HAZARD_NEARBY"


def test_a_hazard_overlapping_the_required_circle_is_flagged():
    hazard = {"box_px": (100, 100, 120, 120)}
    candidate = {"x_px": 115, "y_px": 115}
    result = assess_candidate_safety(
        candidate, [hazard], required_radius_px=22.85, m_per_px=0.0656,
        perception_settings={"hazard_safety_margin_m": 1.0},
    )
    assert result["status"] == "HAZARD_OVERLAP"
    assert result["closest_hazard_distance_m"] < 0


def test_distance_is_negative_when_hazard_box_touches_the_centre():
    hazard = {"box_px": (100, 100, 120, 120)}
    candidate = {"x_px": 110, "y_px": 110}
    distance = distance_to_candidate_m(hazard, candidate, required_radius_px=22.85, m_per_px=0.0656)
    assert distance < 0


def test_no_hazards_found_gives_clear_with_no_closest_distance():
    candidate = {"x_px": 50, "y_px": 50}
    result = assess_candidate_safety(
        candidate, [], required_radius_px=22.85, m_per_px=0.0656,
        perception_settings={"hazard_safety_margin_m": 1.0},
    )
    assert result["status"] == "CLEAR"
    assert result["closest_hazard_distance_m"] is None


def test_a_fully_flat_image_has_no_hazards():
    flat = make_flat_image(150, width=320, height=240)
    hazards = find_hazards(flat, m_per_px=0.0656, perception_settings=settings()["perception"])
    assert hazards == []


def test_tiny_specks_below_the_minimum_size_are_ignored():
    s = settings()
    sc = scene()
    big_min_settings = dict(s["perception"])
    big_min_settings["min_hazard_size_m"] = 50.0
    site = find_landing_candidates(sc["image"], s["perception"], s["mission"])
    hazards = find_hazards(sc["image"], site["m_per_px"], big_min_settings)
    assert hazards == []


def test_invalid_m_per_px_is_rejected():
    with pytest.raises(ValueError):
        find_hazards(make_flat_image(150), m_per_px=0, perception_settings=settings()["perception"])


def test_negative_safety_margin_is_rejected():
    with pytest.raises(ValueError):
        assess_candidate_safety(
            {"x_px": 0, "y_px": 0}, [], required_radius_px=10, m_per_px=0.05,
            perception_settings={"hazard_safety_margin_m": -1.0},
        )
