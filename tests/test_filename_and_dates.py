import json

import pytest

from app.config import settings as settings_module
from app.config.settings import AppSettings
from app.core.filename_builder import build_filename
from app.core.models import Collection, Photo
from app.image.date_stamp import parse_date_from_text


def test_parse_european_date() -> None:
    settings = AppSettings()
    result = parse_date_from_text("14.08.94", 1994, settings)
    assert result.normalized == "1994-08-14"
    assert result.confidence == "high"


def test_parse_us_and_iso() -> None:
    settings = AppSettings()
    iso = parse_date_from_text("1994-08-14", None, settings)
    assert iso.normalized == "1994-08-14"
    stamped = parse_date_from_text("14 08 '94", 1994, settings)
    assert stamped.normalized == "1994-08-14"


def test_implausible_year_is_medium() -> None:
    settings = AppSettings()
    result = parse_date_from_text("14.08.94", 2010, settings)
    assert result.normalized == "1994-08-14"
    assert result.confidence == "medium"


def test_filename_includes_high_confidence_date_only() -> None:
    collection = Collection(
        collection_id="1",
        collection_name="Urlaub 1994",
        folder_name="Urlaub_1994",
        work_dir=".",
    )
    high = Photo(
        photo_id="a",
        scan_id="s",
        segment_relpath="x.png",
        order_in_scan=1,
        date_normalized="1994-08-14",
        date_confidence="high",
    )
    medium = Photo(
        photo_id="b",
        scan_id="s",
        segment_relpath="y.png",
        order_in_scan=2,
        date_normalized="1994-08-14",
        date_confidence="medium",
    )
    assert build_filename(collection, high, 1, 2) == "Urlaub_1994_001_1994-08-14.jpg"
    assert build_filename(collection, medium, 2, 2) == "Urlaub_1994_002.jpg"


def test_date_recognition_is_disabled_by_default() -> None:
    assert AppSettings().ocr_enabled is False


def test_legacy_settings_migrate_date_recognition_to_disabled(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"ocr_enabled": True}), encoding="utf-8")
    monkeypatch.setattr(settings_module, "settings_path", lambda: path)

    settings = settings_module.load_settings()

    assert settings.ocr_enabled is False
    assert json.loads(path.read_text(encoding="utf-8"))["settings_version"] == 2
