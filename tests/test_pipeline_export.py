from pathlib import Path

import cv2
import numpy as np

from app.config.settings import AppSettings
from app.core.collection_manager import CollectionManager


def _write_scan(path: Path) -> None:
    canvas = np.full((1400, 1000, 3), 16, dtype=np.uint8)
    canvas[80:520, 70:430] = (32, 90, 210)
    canvas[80:500, 520:920] = (40, 170, 80)
    cv2.imwrite(str(path), canvas)


def test_two_scans_export_collection_wide_numbers(tmp_path: Path) -> None:
    settings = AppSettings(
        work_dir=str(tmp_path / "work"),
        export_dir=str(tmp_path / "export"),
        archive_raw_scans=False,
    )
    manager = CollectionManager(settings)
    collection = manager.create_collection("Urlaub 1994", 1994, "Test")
    first = tmp_path / "scan1.png"
    second = tmp_path / "scan2.png"
    _write_scan(first)
    _write_scan(second)
    manager.add_scan_from_file(collection, first)
    manager.add_scan_from_file(collection, second)
    assert len(collection.scans) == 2
    assert collection.photo_count() >= 3
    dest = manager.export_collection(collection)
    jpgs = sorted(dest.glob("*.jpg"))
    assert jpgs
    assert jpgs[0].name.startswith("Urlaub_1994_001")
    assert (dest / "collection.json").exists()
    assert collection.status == "exported"
