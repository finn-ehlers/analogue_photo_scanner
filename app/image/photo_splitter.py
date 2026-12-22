from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class ExtractedRegion:
    image: np.ndarray
    bbox: tuple[float, float, float, float]
    angle: float
    area_ratio: float
    touches_border: bool
    order_key: tuple[int, int]


def split_photos(image_bgr: np.ndarray) -> list[ExtractedRegion]:
    height, width = image_bgr.shape[:2]
    mask = _photo_mask(image_bgr)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    min_area = width * height * 0.012
    max_area = width * height * 0.92
    regions: list[ExtractedRegion] = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < min_area or area > max_area:
            continue
        rect = cv2.minAreaRect(contour)
        box = cv2.boxPoints(rect)
        warped = _four_point_warp(image_bgr, box)
        if warped is None or warped.size == 0:
            continue
        xs, ys = box[:, 0], box[:, 1]
        x, y, w, h = float(xs.min()), float(ys.min()), float(xs.max() - xs.min()), float(ys.max() - ys.min())
        margin = 8
        touches = x <= margin or y <= margin or x + w >= width - margin or y + h >= height - margin
        row = int(y / max(height * 0.12, 1))
        regions.append(
            ExtractedRegion(
                image=warped,
                bbox=(x, y, w, h),
                angle=float(rect[2]),
                area_ratio=float(area / (width * height)),
                touches_border=touches,
                order_key=(row, int(x)),
            )
        )
    regions.sort(key=lambda item: item.order_key)
    return regions


def _photo_mask(image_bgr: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    height, width = gray.shape
    border = np.concatenate(
        [gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1], gray[1, :], gray[-2, :]]
    )
    background = float(np.median(border))
    if background > 140:
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blur, 25, 90)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (21, 21))
        mask = cv2.dilate(edges, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=3)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7)))
        filled = np.zeros_like(mask)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(filled, contours, -1, 255, thickness=cv2.FILLED)
        return filled
    blur = cv2.GaussianBlur(gray, (7, 7), 0)
    if background < 80:
        _, mask = cv2.threshold(blur, max(int(background) + 25, 40), 255, cv2.THRESH_BINARY)
    else:
        _, mask = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if np.mean(mask) > 127:
            mask = cv2.bitwise_not(mask)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (11, 11))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    return mask


def _order_points(pts: np.ndarray) -> np.ndarray:
    points = np.array(pts, dtype=np.float32)
    s = points.sum(axis=1)
    diff = np.diff(points, axis=1).reshape(-1)
    return np.array(
        [
            points[np.argmin(s)],
            points[np.argmin(diff)],
            points[np.argmax(s)],
            points[np.argmax(diff)],
        ],
        dtype=np.float32,
    )


def _four_point_warp(image: np.ndarray, pts: np.ndarray) -> np.ndarray | None:
    rect = _order_points(pts)
    (tl, tr, br, bl) = rect
    width_a = np.linalg.norm(br - bl)
    width_b = np.linalg.norm(tr - tl)
    height_a = np.linalg.norm(tr - br)
    height_b = np.linalg.norm(tl - bl)
    max_w = int(max(width_a, width_b))
    max_h = int(max(height_a, height_b))
    if max_w < 32 or max_h < 32:
        return None
    dest = np.array([[0, 0], [max_w - 1, 0], [max_w - 1, max_h - 1], [0, max_h - 1]], dtype=np.float32)
    matrix = cv2.getPerspectiveTransform(rect, dest)
    return cv2.warpPerspective(image, matrix, (max_w, max_h))
