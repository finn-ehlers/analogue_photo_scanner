from __future__ import annotations

import logging

import cv2
import numpy as np

logger = logging.getLogger(__name__)


def maybe_osd_rotate(image_bgr: np.ndarray, tesseract_available: bool) -> tuple[np.ndarray, str, int]:
    if not tesseract_available:
        return image_bgr, "geometry_only", 0
    try:
        import pytesseract

        osd = pytesseract.image_to_osd(image_bgr)
    except Exception:
        logger.info("OSD orientation detection failed.")
        return image_bgr, "uncertain", 0
    rotate = 0
    conf = 0.0
    for line in osd.splitlines():
        if "Rotate:" in line:
            rotate = int(line.split(":")[-1].strip())
        if "Orientation confidence:" in line:
            conf = float(line.split(":")[-1].strip())
    if rotate in {90, 180, 270} and conf >= 3.0:
        rotated = _rotate_cw(image_bgr, rotate)
        return rotated, "corrected", rotate
    if rotate:
        return image_bgr, "uncertain", 0
    return image_bgr, "upright", 0


def _rotate_cw(image: np.ndarray, degrees: int) -> np.ndarray:
    if degrees == 90:
        return cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)
    if degrees == 180:
        return cv2.rotate(image, cv2.ROTATE_180)
    if degrees == 270:
        return cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)
    return image
