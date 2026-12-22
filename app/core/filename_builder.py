from __future__ import annotations

from app.core.models import Collection, Photo
from app.core.paths import sanitize_folder_name


def number_width(count: int) -> int:
    return max(3, len(str(max(count, 1))))


def build_filename(collection: Collection, photo: Photo, sequence: int, total: int) -> str:
    width = number_width(total)
    stem = sanitize_folder_name(collection.folder_name)
    name = f"{stem}_{sequence:0{width}d}"
    if photo.date_confidence == "high" and photo.date_normalized:
        name = f"{name}_{photo.date_normalized}"
    return f"{name}.jpg"
