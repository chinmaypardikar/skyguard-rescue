"""Loading images and checking whether an image is good enough to analyse.

OpenCV facts worth remembering:
- Colour order is BLUE, GREEN, RED (BGR), not RGB.
- An image is a NumPy array indexed [row, column] = [y, x]. y grows DOWNWARDS.
- Pixel values are 0 (black) to 255 (white), type uint8.

The thresholds in config/settings.json ("perception") are ASSUMED and must be tuned on real
photos from the real camera.
"""

from pathlib import Path

import cv2
import numpy as np


class ImageError(Exception):
    """Raised when an image cannot be loaded or is not usable."""


def load_image(path):
    """Read an image file as a colour (BGR) array. Raises ImageError with a clear message."""
    path = Path(path)
    if not path.exists():
        raise ImageError(f"Image file not found: {path}")
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise ImageError(f"Could not read {path} as an image")
    return image


def to_gray(image):
    """Convert a colour image to a single grey channel."""
    _check_image(image)
    if image.ndim == 2:
        return image.copy()
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def resize_to_width(image, width_px):
    """Resize keeping the shape. Big photos are shrunk so every image is analysed at the same scale."""
    _check_image(image)
    if width_px < 16:
        raise ValueError(f"Width must be at least 16 pixels, got {width_px}")
    height, width = image.shape[:2]
    if width == width_px:
        return image.copy()
    scale = width_px / width
    new_height = max(1, round(height * scale))
    method = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
    return cv2.resize(image, (int(width_px), new_height), interpolation=method)


def _check_image(image):
    if not isinstance(image, np.ndarray) or image.size == 0:
        raise ImageError("The image is empty or not an image array")
    if image.ndim not in (2, 3):
        raise ImageError(f"The image must have 2 or 3 dimensions, got {image.ndim}")
    if image.dtype != np.uint8:
        raise ImageError(f"The image must be 8-bit (uint8), got {image.dtype}")


def image_quality(image, perception_settings):
    """Brightness, contrast and detail of an image, with warnings.

    usable is False only when the image is too dark or too bright to analyse at all.
    Low contrast and low detail are WARNINGS only: a smooth, even ground (which is exactly what
    we want for landing) also has low contrast and low detail, so one frame cannot tell
    'blurry' from 'featureless'.
    """
    settings = perception_settings
    if settings["min_brightness"] >= settings["max_brightness"]:
        raise ValueError("min_brightness must be lower than max_brightness")

    analysis = resize_to_width(image, settings["analysis_width_px"])
    gray = to_gray(analysis)

    brightness = float(gray.mean())
    contrast = float(gray.std())
    detail = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    flags = {
        "too_dark": brightness < settings["min_brightness"],
        "too_bright": brightness > settings["max_brightness"],
        "low_contrast": contrast < settings["min_contrast"],
        "low_detail": detail < settings["min_detail"],
    }
    warnings = []
    if flags["too_dark"]:
        warnings.append("Image is too dark to analyse.")
    if flags["too_bright"]:
        warnings.append("Image is too bright (over-exposed) to analyse.")
    if flags["low_contrast"]:
        warnings.append("Low contrast: flat lighting, or a very even surface.")
    if flags["low_detail"]:
        warnings.append("Low detail: the image is blurry OR the ground is featureless.")

    return {
        "brightness": brightness,
        "contrast": contrast,
        "detail": detail,
        "flags": flags,
        "usable": not (flags["too_dark"] or flags["too_bright"]),
        "warnings": warnings,
    }


if __name__ == "__main__":
    import sys

    from app.config import load_settings
    from perception.synthetic import make_demo_scene

    settings = load_settings()["perception"]
    data_images = Path(__file__).resolve().parent.parent / "data" / "images"

    if len(sys.argv) > 1:
        source = Path(sys.argv[1])
        image = load_image(source)
        label = f"your photo {source.name}"
        stem = source.stem
    else:
        image = make_demo_scene()["image"]
        label = "SYNTHETIC demo scene (made by code, NOT a real photo)"
        stem = "synthetic_demo_scene"
        data_images.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(data_images / f"{stem}.png"), image)

    height, width = image.shape[:2]
    print(f"Image  : {label}")
    print(f"Size   : {width} x {height} pixels (analysed at {settings['analysis_width_px']} px wide)")

    quality = image_quality(image, settings)
    print(f"Brightness: {quality['brightness']:.1f}  (usable range {settings['min_brightness']} to {settings['max_brightness']})")
    print(f"Contrast  : {quality['contrast']:.1f}  (warning below {settings['min_contrast']})")
    print(f"Detail    : {quality['detail']:.1f}  (warning below {settings['min_detail']})")
    print(f"Usable for analysis: {quality['usable']}")
    for warning in quality["warnings"]:
        print(f"  WARNING: {warning}")

    print()
    print("WHAT IF THE SAME PHOTO WERE DARKER OR BRIGHTER? (simulated by scaling the pixel values)")
    print("  version        brightness   usable")
    for name, factor in [("original", 1.0), ("very dark", 0.3), ("very bright", 2.2)]:
        variant = cv2.convertScaleAbs(image, alpha=factor)
        result = image_quality(variant, settings)
        print(f"  {name:<13} {result['brightness']:>10.1f}   {result['usable']}")

    data_images.mkdir(parents=True, exist_ok=True)
    gray_path = data_images / f"{stem}_gray.png"
    cv2.imwrite(str(gray_path), to_gray(resize_to_width(image, settings["analysis_width_px"])))
    print(f"Saved the grey analysis copy to {gray_path}")
