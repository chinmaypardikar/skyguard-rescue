"""Tests for image loading and image quality checks.

The images used here are SYNTHETIC (made by code). They prove the code behaves correctly on
known inputs. They say nothing about performance on real photos.
"""

import cv2
import numpy as np
import pytest

from perception.image_basics import (
    ImageError,
    image_quality,
    load_image,
    resize_to_width,
    to_gray,
)
from perception.synthetic import make_demo_scene, make_flat_image, make_noise_image
from tests.test_config import valid_settings


def settings():
    return valid_settings()["perception"]


def test_demo_scene_has_the_expected_shape_and_boxes():
    scene = make_demo_scene()
    assert scene["image"].shape == (480, 640, 3)
    assert scene["image"].dtype == np.uint8
    sx0, sy0, sx1, sy1 = scene["smooth_box"]
    ox0, oy0, ox1, oy1 = scene["obstacle_box"]
    assert 0 <= sx0 < sx1 <= 640 and 0 <= sy0 < sy1 <= 480
    assert sx0 <= ox0 < ox1 <= sx1 and sy0 <= oy0 < oy1 <= sy1      # the obstacle stands on the smooth area


def test_demo_scene_is_reproducible_for_the_same_seed():
    first = make_demo_scene(seed=3)["image"]
    second = make_demo_scene(seed=3)["image"]
    other = make_demo_scene(seed=4)["image"]
    assert np.array_equal(first, second)
    assert not np.array_equal(first, other)


def test_dark_image_is_not_usable():
    result = image_quality(make_flat_image(20), settings())
    assert result["flags"]["too_dark"] is True
    assert result["usable"] is False


def test_over_exposed_image_is_not_usable():
    result = image_quality(make_flat_image(230), settings())
    assert result["flags"]["too_bright"] is True
    assert result["usable"] is False


def test_flat_mid_grey_is_usable_but_has_warnings():
    result = image_quality(make_flat_image(128), settings())
    assert result["usable"] is True
    assert result["flags"]["low_contrast"] is True
    assert result["flags"]["low_detail"] is True
    assert len(result["warnings"]) == 2


def test_noisy_image_has_contrast_and_detail():
    result = image_quality(make_noise_image(), settings())
    assert result["flags"]["low_contrast"] is False
    assert result["flags"]["low_detail"] is False
    assert result["detail"] > 500


def test_demo_scene_is_usable_without_warnings():
    result = image_quality(make_demo_scene()["image"], settings())
    assert result["usable"] is True
    assert result["warnings"] == []


def test_brightness_limits_are_inclusive():
    assert image_quality(make_flat_image(50), settings())["flags"]["too_dark"] is False
    assert image_quality(make_flat_image(49), settings())["flags"]["too_dark"] is True
    assert image_quality(make_flat_image(200), settings())["flags"]["too_bright"] is False
    assert image_quality(make_flat_image(201), settings())["flags"]["too_bright"] is True


def test_resize_keeps_the_shape():
    resized = resize_to_width(make_demo_scene()["image"], 320)
    assert resized.shape == (240, 320, 3)


def test_resize_to_the_same_width_returns_a_copy():
    image = make_flat_image(100)
    same = resize_to_width(image, image.shape[1])
    assert np.array_equal(same, image)
    assert same is not image


def test_grey_conversion_has_two_dimensions():
    gray = to_gray(make_demo_scene()["image"])
    assert gray.shape == (480, 640)


def test_quality_does_not_depend_on_the_photo_resolution():
    original = make_demo_scene()["image"]
    big = cv2.resize(original, (1280, 960), interpolation=cv2.INTER_LINEAR)
    small_result = image_quality(original, settings())
    big_result = image_quality(big, settings())
    assert big_result["brightness"] == pytest.approx(small_result["brightness"], abs=2.0)


def test_load_image_round_trip(tmp_path):
    image = make_demo_scene()["image"]
    path = tmp_path / "scene.png"
    cv2.imwrite(str(path), image)
    assert np.array_equal(load_image(path), image)


def test_loading_a_missing_file_gives_a_clear_error(tmp_path):
    with pytest.raises(ImageError):
        load_image(tmp_path / "does_not_exist.jpg")


def test_loading_a_file_that_is_not_an_image_gives_a_clear_error(tmp_path):
    path = tmp_path / "fake.png"
    path.write_text("this is not an image", encoding="utf-8")
    with pytest.raises(ImageError):
        load_image(path)


def test_invalid_image_arrays_are_rejected():
    with pytest.raises(ImageError):
        to_gray(np.zeros((0, 0, 3), dtype=np.uint8))
    with pytest.raises(ImageError):
        to_gray(np.zeros((10, 10, 3), dtype=np.float32))
    with pytest.raises(ImageError):
        to_gray("not an image")


def test_invalid_settings_and_sizes_are_rejected():
    broken = settings()
    broken["min_brightness"] = 200
    broken["max_brightness"] = 50
    with pytest.raises(ValueError):
        image_quality(make_flat_image(100), broken)
    with pytest.raises(ValueError):
        resize_to_width(make_flat_image(100), 8)
    with pytest.raises(ValueError):
        make_flat_image(300)
    with pytest.raises(ValueError):
        make_demo_scene(width=50)
