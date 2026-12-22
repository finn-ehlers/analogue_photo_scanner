from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


def settings_path() -> Path:
    root = Path.home() / "AppData" / "Roaming" / "AnalogPhotoScanner"
    root.mkdir(parents=True, exist_ok=True)
    return root / "settings.json"


@dataclass
class AppSettings:
    settings_version: int = 2
    work_dir: str = str(Path.home() / "Documents" / "AnalogScanner" / "work")
    export_dir: str = str(Path.home() / "Pictures" / "Analog")
    naps2_console: str = r"C:\Program Files\NAPS2\NAPS2.Console.exe"
    tesseract_cmd: str = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    scanner_driver: str = "wia"
    scanner_device: str = ""
    naps2_profile: str = ""
    dpi: int = 600
    page_size: str = "a4"
    bitdepth: str = "color"
    source: str = "glass"
    jpeg_quality: int = 95
    raw_format: str = "png"
    archive_raw_scans: bool = False
    ocr_year_min: int = 1950
    ocr_year_max: int = 2015
    ocr_high_confidence: float = 70.0
    ocr_medium_confidence: float = 45.0
    ocr_enabled: bool = False
    scan_timeout_seconds: int = 300
    extra: dict = field(default_factory=dict)

    def work_path(self) -> Path:
        return Path(self.work_dir)

    def export_path(self) -> Path:
        return Path(self.export_dir)


def load_settings() -> AppSettings:
    path = settings_path()
    if not path.exists():
        settings = AppSettings()
        save_settings(settings)
        return settings
    data = json.loads(path.read_text(encoding="utf-8"))
    known = {k: v for k, v in data.items() if k in AppSettings.__dataclass_fields__}
    if "settings_version" not in data:
        # Older releases defaulted to OCR on, so migrate their saved default once.
        known["ocr_enabled"] = False
        settings = AppSettings(**known)
        save_settings(settings)
        return settings
    return AppSettings(**known)


def save_settings(settings: AppSettings) -> None:
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(settings), indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
