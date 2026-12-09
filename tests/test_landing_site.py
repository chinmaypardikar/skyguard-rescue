"""
Tests for the landing-site perception module.

Run with: pytest test_landing_site.py -v
"""

import numpy as np
import pytest
from skimage import data
import cv2

from perception.landing_site import assess_landing_zone, LandingSiteAssessment, Detection


def test_empty_field_is_safe():
    """A plain, featureless frame (simulating a clear field) should be reported safe."""
    empty_zone = np.full((480, 640, 3), 200, dtype=np.uint8)
    result = assess_landing_zone(empty_zone)
    assert result.safe is True
    assert result.detections == []
    assert "No people detected" in result.verdict


def test_photo_with_person_is_unsafe():
    """A real photo containing a person must be flagged unsafe."""
    person_photo = cv2.cvtColor(data.astronaut(), cv2.COLOR_RGB2BGR)
    result = assess_landing_zone(person_photo)
    assert result.safe is False
    assert len(result.detections) >= 1
    assert "UNSAFE" in result.verdict


def test_detections_have_expected_fields():
    """Each detection should carry a bounding box and a confidence score."""
    person_photo = cv2.cvtColor(data.astronaut(), cv2.COLOR_RGB2BGR)
    result = assess_landing_zone(person_photo)
    for d in result.detections:
        assert isinstance(d, Detection)
        assert d.width > 0
        assert d.height > 0
        assert isinstance(d.confidence, float)


def test_missing_file_raises_clear_error():
    """Passing a bad file path should fail with a clear error, not a silent crash."""
    with pytest.raises(FileNotFoundError):
        assess_landing_zone("this_file_does_not_exist.jpg")


def test_bad_input_type_raises_type_error():
    """Passing something that is neither a path nor an array should raise TypeError."""
    with pytest.raises(TypeError):
        assess_landing_zone(12345)


def test_min_confidence_filters_detections():
    """A very high min_confidence should filter out all detections."""
    person_photo = cv2.cvtColor(data.astronaut(), cv2.COLOR_RGB2BGR)
    result = assess_landing_zone(person_photo, min_confidence=999.0)
    assert result.detections == []
    assert result.safe is True
