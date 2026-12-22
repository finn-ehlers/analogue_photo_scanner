from __future__ import annotations

from datetime import datetime
from pathlib import Path

import piexif
from PIL import Image

from app import APP_NAME, APP_VERSION
from app.core.models import Photo


def write_jpeg_with_metadata(source: Path, dest: Path, photo: Photo, quality: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as image:
        rgb = image.convert("RGB")
        exif_bytes = _build_exif(photo)
        rgb.save(dest, format="JPEG", quality=quality, subsampling=0, exif=exif_bytes)


def _build_exif(photo: Photo) -> bytes:
    zeroth = {
        piexif.ImageIFD.Software: f"{APP_NAME} {APP_VERSION}".encode("utf-8"),
        piexif.ImageIFD.Artist: APP_NAME.encode("utf-8"),
    }
    exif: dict[int, object] = {}
    if photo.date_confidence == "high" and photo.date_normalized:
        stamp = datetime.strptime(photo.date_normalized, "%Y-%m-%d").strftime("%Y:%m:%d 00:00:00")
        encoded = stamp.encode("utf-8")
        zeroth[piexif.ImageIFD.DateTime] = encoded
        exif[piexif.ExifIFD.DateTimeOriginal] = encoded
        exif[piexif.ExifIFD.DateTimeDigitized] = encoded
        comment = f"DateTimeOriginal from OCR ({photo.date_confidence}): {photo.date_text_ocr or ''}"
        exif[piexif.ExifIFD.UserComment] = b"ASCII\x00\x00\x00" + comment.encode("ascii", errors="replace")
    else:
        comment = "No capture date written. Scan time is not used as DateTimeOriginal."
        exif[piexif.ExifIFD.UserComment] = b"ASCII\x00\x00\x00" + comment.encode("ascii")
    return piexif.dump({"0th": zeroth, "Exif": exif, "GPS": {}, "1st": {}, "thumbnail": None})
