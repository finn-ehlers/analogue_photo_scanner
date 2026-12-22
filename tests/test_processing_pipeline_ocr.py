from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from app.config.settings import AppSettings
from app.core.models import Collection, Scan
from app.core.processing_pipeline import ProcessingPipeline


@pytest.mark.parametrize(
    ("ocr_enabled", "detect_dates"),
    [(False, True), (True, False)],
)
def test_process_scan_skips_date_ocr_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    ocr_enabled: bool,
    detect_dates: bool,
) -> None:
    settings = AppSettings(work_dir=str(tmp_path), ocr_enabled=ocr_enabled)
    pipeline = ProcessingPipeline(settings)
    image = np.zeros((20, 20, 3), dtype=np.uint8)
    collection = Collection("collection", "Test", "Test", str(tmp_path))
    scan = Scan("scan", 1, "raw.png")

    monkeypatch.setattr("app.core.processing_pipeline.cv2.imread", lambda *_args: image)
    monkeypatch.setattr("app.core.processing_pipeline.cv2.imwrite", lambda *_args: True)
    monkeypatch.setattr(
        "app.core.processing_pipeline.split_photos",
        lambda _image: [SimpleNamespace(image=image, bbox=(0, 0, 20, 20))],
    )
    monkeypatch.setattr(
        "app.core.processing_pipeline.maybe_osd_rotate",
        lambda photo, _ocr_ready: (photo, "ok", 0),
    )
    monkeypatch.setattr("app.core.processing_pipeline.assess_region", lambda *_args: [])

    def unexpected_ocr(*_args):
        raise AssertionError("Date OCR must not run when disabled")

    monkeypatch.setattr(pipeline, "_detect_date", unexpected_ocr)
    result = pipeline.process_scan(collection, scan, detect_dates=detect_dates)

    assert result.status == "processed"
    assert len(result.photos) == 1
    assert result.photos[0].date_normalized is None