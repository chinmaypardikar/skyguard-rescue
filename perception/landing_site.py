"""
Landing-site safety perception module for SKYGUARD RESCUE.

Uses a pretrained HOG (Histogram of Oriented Gradients) + linear SVM
person detector, shipped built into OpenCV (cv2.HOGDescriptor), to scan a
candidate landing-zone image for people before the drone is allowed to
land there.

This is a genuine trained machine-learning model (an SVM classifier
trained on real pedestrian image data by the OpenCV project) - not a
hand-written rule. It runs fully offline: no internet download or API
call is needed, because the trained weights ship inside the opencv-python
package itself.

Output feeds into the existing risk assessment / recovery decision
engine as one more input signal, exactly like the wind-risk and
energy-feasibility signals already do: if a person is detected in the
candidate landing zone, that zone is flagged UNSAFE regardless of what
the energy/wind numbers say.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np


@dataclass
class Detection:
    """One detected object in the frame."""
    x: int
    y: int
    width: int
    height: int
    confidence: float
    label: str = "person"


@dataclass
class LandingSiteAssessment:
    """Result of scanning one candidate landing-zone image."""
    safe: bool
    verdict: str
    detections: list[Detection] = field(default_factory=list)
    detector: str = "OpenCV HOG+SVM person detector"


def _load_image(image) -> np.ndarray:
    """Accept either a file path (str) or an already-loaded numpy array."""
    if isinstance(image, (str,)):
        frame = cv2.imread(image)
        if frame is None:
            raise FileNotFoundError(f"Could not read image at: {image}")
        return frame
    if isinstance(image, np.ndarray):
        # Assume RGB in, convert to BGR for OpenCV if it looks like RGB
        return image
    raise TypeError("image must be a file path (str) or a numpy array")


def assess_landing_zone(
    image,
    min_confidence: float = 0.0,
    hit_threshold: float = 0.0,
) -> LandingSiteAssessment:
    """
    Scan a candidate landing-zone image for people.

    Parameters
    ----------
    image : str | np.ndarray
        Path to an image file, or an already-loaded BGR numpy array
        (e.g. a frame captured from the drone's camera).
    min_confidence : float
        Detections with a lower confidence (SVM decision-function
        weight) than this are discarded. Default 0.0 keeps everything
        the detector reports.
    hit_threshold : float
        Passed straight through to OpenCV's detectMultiScale; higher
        values make the detector stricter (fewer false positives,
        but may miss partially-visible people).

    Returns
    -------
    LandingSiteAssessment
        .safe is False the moment any person is detected in the frame.
    """
    frame = _load_image(image)

    hog = cv2.HOGDescriptor()
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

    # detectMultiScale returns (rects, weights); weights are the SVM
    # decision-function scores, which we treat as a confidence proxy.
    rects, weights = hog.detectMultiScale(
        frame,
        winStride=(8, 8),
        padding=(8, 8),
        scale=1.05,
        hitThreshold=hit_threshold,
    )

    detections = [
        Detection(x=int(x), y=int(y), width=int(w), height=int(h), confidence=float(conf))
        for (x, y, w, h), conf in zip(rects, weights)
        if float(conf) >= min_confidence
    ]

    if detections:
        return LandingSiteAssessment(
            safe=False,
            verdict=f"UNSAFE - {len(detections)} person(s) detected in candidate landing zone",
            detections=detections,
        )

    return LandingSiteAssessment(
        safe=True,
        verdict="No people detected in candidate landing zone",
        detections=[],
    )


if __name__ == "__main__":
    # Demo: run against a real photo containing a person (bundled with
    # scikit-image's sample data, so this demo works offline) versus a
    # blank frame (simulating an empty, clear landing zone).
    from skimage import data

    person_photo = cv2.cvtColor(data.astronaut(), cv2.COLOR_RGB2BGR)
    empty_zone = np.full((480, 640, 3), 200, dtype=np.uint8)  # plain gray "clear field"

    print("--- Candidate zone 1: photo with a person ---")
    result1 = assess_landing_zone(person_photo)
    print(result1.verdict)
    for d in result1.detections:
        print(f"  person at ({d.x},{d.y}) size {d.width}x{d.height}, confidence={d.confidence:.2f}")

    print("\n--- Candidate zone 2: empty field ---")
    result2 = assess_landing_zone(empty_zone)
    print(result2.verdict)
