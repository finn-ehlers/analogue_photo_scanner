from __future__ import annotations

from app.image.photo_splitter import ExtractedRegion


def assess_region(region: ExtractedRegion, scan_shape: tuple[int, int]) -> list[str]:
    warnings: list[str] = []
    height, width = region.image.shape[:2]
    scan_h, scan_w = scan_shape[:2]
    if region.area_ratio < 0.02:
        warnings.append("unusually_small")
    if region.area_ratio > 0.55:
        warnings.append("possibly_merged")
    if height == 0 or width == 0:
        warnings.append("empty_segment")
        return warnings
    ratio = max(width, height) / max(min(width, height), 1)
    if ratio > 2.8:
        warnings.append("unusual_aspect_ratio")
    if region.touches_border:
        warnings.append("touches_scan_border")
    min_px = int(min(scan_w, scan_h) * 0.08)
    if width < min_px or height < min_px:
        warnings.append("unusually_small")
    return sorted(set(warnings))
