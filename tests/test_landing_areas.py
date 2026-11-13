"""Tests for candidate landing-area detection (Week 4 Step B)."""
import pytest

from perception.landing_areas import (
    find_landing_candidates,
    ground_resolution_m_per_px,
    smooth_area_mask,
)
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


def test_the_pavement_area_is_detected_as_smooth():
    s = settings()
    sc = scene()
    mask = smooth_area_mask(sc["image"], s["perception"])
    x0, y0, x1, y1 = sc["pavement_box"]
    pavement_region = mask[y0 + 10:y1 - 10, x0 + 10:x1 - 10]
    assert pavement_region.mean() > 0.8


def test_the_pond_is_not_marked_smooth_despite_looking_flat():
    s = settings()
    sc = scene()
    mask = smooth_area_mask(sc["image"], s["perception"])
    x0, y0, x1, y1 = sc["pond_box"]
    pond_region = mask[y0 + 10:y1 - 10, x0 + 10:x1 - 10]
    assert pond_region.mean() < 0.1


def test_at_least_one_candidate_is_found_on_the_pavement():
    s = settings()
    sc = scene()
    site = find_landing_candidates(sc["image"], s["perception"], s["mission"])
    assert site["usable"]
    assert any(inside(sc["pavement_box"], (c["x_px"], c["y_px"])) for c in site["candidates"])


def test_no_candidate_is_placed_in_the_pond():
    s = settings()
    sc = scene()
    site = find_landing_candidates(sc["image"], s["perception"], s["mission"])
    for c in site["candidates"]:
        assert not inside(sc["pond_box"], (c["x_px"], c["y_px"]))


def test_the_small_patch_alone_is_too_small_for_a_candidate():
    s = settings()
    sc = scene()
    site = find_landing_candidates(sc["image"], s["perception"], s["mission"])
    for c in site["candidates"]:
        assert not inside(sc["small_patch_box"], (c["x_px"], c["y_px"]))


def test_candidates_are_spread_apart_not_clustered_together():
    s = settings()
    sc = scene()
    site = find_landing_candidates(sc["image"], s["perception"], s["mission"])
    candidates = site["candidates"]
    for i in range(len(candidates)):
        for j in range(i + 1, len(candidates)):
            dx = candidates[i]["x_px"] - candidates[j]["x_px"]
            dy = candidates[i]["y_px"] - candidates[j]["y_px"]
            distance = (dx ** 2 + dy ** 2) ** 0.5
            assert distance >= site["required_radius_px"] * 0.9


def test_ground_resolution_increases_with_altitude():
    low = ground_resolution_m_per_px(altitude_m=20, camera_hfov_deg=70, image_width_px=640)
    high = ground_resolution_m_per_px(altitude_m=60, camera_hfov_deg=70, image_width_px=640)
    assert high > low


def test_ground_resolution_rejects_non_positive_altitude():
    with pytest.raises(ValueError):
        ground_resolution_m_per_px(altitude_m=0, camera_hfov_deg=70, image_width_px=640)


def test_ground_resolution_rejects_non_positive_width():
    with pytest.raises(ValueError):
        ground_resolution_m_per_px(altitude_m=30, camera_hfov_deg=70, image_width_px=0)


def test_a_completely_flat_image_is_entirely_smooth():
    s = settings()
    flat = make_flat_image(150, width=320, height=240)
    mask = smooth_area_mask(flat, s["perception"])
    assert mask.mean() > 0.95


def test_a_too_dark_image_has_no_usable_candidates():
    s = settings()
    dark = make_flat_image(5, width=320, height=240)
    site = find_landing_candidates(dark, s["perception"], s["mission"])
    assert site["usable"] is False
    assert site["candidates"] == []


def test_requesting_more_candidates_than_fit_returns_fewer():
    s = settings()
    sc = scene()
    perception_settings = dict(s["perception"])
    perception_settings["max_candidates"] = 20
    site = find_landing_candidates(sc["image"], perception_settings, s["mission"])
    assert len(site["candidates"]) < 20


def test_required_radius_matches_landing_zone_diameter_setting():
    s = settings()
    sc = scene()
    site = find_landing_candidates(sc["image"], s["perception"], s["mission"])
    round_trip_diameter_m = site["required_radius_px"] * 2 * site["m_per_px"]
    assert round_trip_diameter_m == pytest.approx(s["perception"]["landing_zone_diameter_m"], rel=1e-6)
