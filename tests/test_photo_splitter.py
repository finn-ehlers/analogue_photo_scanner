import cv2
import numpy as np

from app.image.photo_splitter import split_photos


def test_splits_three_photos_on_dark_background() -> None:
    canvas = np.full((1600, 1200, 3), 18, dtype=np.uint8)
    boxes = [(80, 70, 420, 520), (620, 90, 430, 500), (180, 820, 700, 520)]
    colors = [(40, 80, 200), (60, 180, 90), (200, 90, 40)]
    for (x, y, w, h), color in zip(boxes, colors, strict=True):
        canvas[y : y + h, x : x + w] = color
        cv2.rectangle(canvas, (x, y), (x + w, y + h), (30, 30, 30), 3)
    regions = split_photos(canvas)
    assert len(regions) == 3
    assert regions[0].order_key[0] <= regions[-1].order_key[0]
