from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

import cv2
import numpy as np

from app.config.settings import AppSettings

DATE_PATTERNS = [
    re.compile(r"\b(\d{1,2})[.\-/ ](\d{1,2})[.\-/ ]['’`]?(\d{2,4})\b"),
    re.compile(r"\b(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})\b"),
    re.compile(r"\b(\d{1,2})\s+(\d{1,2})\s+['’`](\d{2})\b"),
]


@dataclass
class DateResult:
    raw_text: str
    normalized: str | None
    confidence: str
    ocr_confidence: float | None = None


def parse_date_from_text(text: str, estimated_year: int | None, settings: AppSettings) -> DateResult:
    compact = re.sub(r"\s+", " ", text.strip())
    if not compact:
        return DateResult("", None, "none")
    for pattern in DATE_PATTERNS:
        match = pattern.search(compact)
        if not match:
            continue
        groups = match.groups()
        try:
            if len(groups[0]) == 4:
                year, month, day = int(groups[0]), int(groups[1]), int(groups[2])
            else:
                day, month, year = int(groups[0]), int(groups[1]), _expand_year(int(groups[2]), estimated_year, settings)
            parsed = date(year, month, day)
        except ValueError:
            continue
        if parsed.year < settings.ocr_year_min or parsed.year > settings.ocr_year_max:
            return DateResult(match.group(0), parsed.isoformat(), "medium")
        if estimated_year is not None and abs(parsed.year - estimated_year) > 8:
            return DateResult(match.group(0), parsed.isoformat(), "medium")
        return DateResult(match.group(0), parsed.isoformat(), "high")
    return DateResult(compact[:80], None, "none")


def _expand_year(year: int, estimated_year: int | None, settings: AppSettings) -> int:
    if year >= 100:
        return year
    if estimated_year is not None:
        century = (estimated_year // 100) * 100
        candidate = century + year
        if abs(candidate - estimated_year) <= 20:
            return candidate
        alt = candidate - 100 if candidate > estimated_year else candidate + 100
        if settings.ocr_year_min <= alt <= settings.ocr_year_max:
            return alt
        return candidate
    pivot = 0 if settings.ocr_year_max >= 2000 else 100
    candidate = 1900 + year if year >= pivot else 2000 + year
    if candidate > settings.ocr_year_max:
        candidate = 1900 + year
    if candidate < settings.ocr_year_min:
        candidate = 2000 + year
    return candidate


def crop_stamp_regions(image_bgr: np.ndarray) -> list[np.ndarray]:
    h, w = image_bgr.shape[:2]
    bottom = image_bgr[int(h * 0.78) :, :]
    right = image_bgr[:, int(w * 0.78) :]
    top = image_bgr[: int(h * 0.18), :]
    return [bottom, right, cv2.rotate(right, cv2.ROTATE_90_COUNTERCLOCKWISE), top]


def preprocess_variants(image_bgr: np.ndarray) -> list[np.ndarray]:
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    scaled = cv2.resize(gray, None, fx=2.2, fy=2.2, interpolation=cv2.INTER_CUBIC)
    contrast = cv2.convertScaleAbs(scaled, alpha=1.8, beta=10)
    _, thresh = cv2.threshold(contrast, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    inverted = cv2.bitwise_not(thresh)
    return [scaled, contrast, thresh, inverted]
