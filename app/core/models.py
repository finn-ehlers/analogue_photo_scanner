from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id() -> str:
    return str(uuid4())


@dataclass
class Photo:
    photo_id: str
    scan_id: str
    segment_relpath: str
    order_in_scan: int
    date_text_ocr: str | None = None
    date_normalized: str | None = None
    date_confidence: str = "none"
    ocr_raw_confidence: float | None = None
    orientation_status: str = "geometry_only"
    review_required: bool = False
    warnings: list[str] = field(default_factory=list)
    deleted: bool = False
    rotation_applied: int = 0
    manual: bool = False
    bbox: list[float] | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Photo:
        return cls(
            photo_id=data["photo_id"],
            scan_id=data["scan_id"],
            segment_relpath=data["segment_relpath"],
            order_in_scan=int(data.get("order_in_scan", 0)),
            date_text_ocr=data.get("date_text_ocr"),
            date_normalized=data.get("date_normalized"),
            date_confidence=data.get("date_confidence", "none"),
            ocr_raw_confidence=data.get("ocr_raw_confidence"),
            orientation_status=data.get("orientation_status", "geometry_only"),
            review_required=bool(data.get("review_required", False)),
            warnings=list(data.get("warnings") or []),
            deleted=bool(data.get("deleted", False)),
            rotation_applied=int(data.get("rotation_applied", 0)),
            manual=bool(data.get("manual", False)),
            bbox=data.get("bbox"),
        )


@dataclass
class Scan:
    scan_id: str
    scan_number: int
    raw_scan_relpath: str
    status: str = "pending"
    error_message: str | None = None
    created_at: str = field(default_factory=utc_now)
    photos: list[Photo] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Scan:
        return cls(
            scan_id=data["scan_id"],
            scan_number=int(data["scan_number"]),
            raw_scan_relpath=data["raw_scan_relpath"],
            status=data.get("status", "pending"),
            error_message=data.get("error_message"),
            created_at=data.get("created_at", utc_now()),
            photos=[Photo.from_dict(item) for item in data.get("photos") or []],
        )


@dataclass
class Collection:
    collection_id: str
    collection_name: str
    folder_name: str
    work_dir: str
    estimated_year: int | None = None
    notes: str = ""
    status: str = "in_progress"
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)
    export_path: str | None = None
    scans: list[Scan] = field(default_factory=list)

    def active_photos(self) -> list[Photo]:
        photos: list[Photo] = []
        for scan in sorted(self.scans, key=lambda item: item.scan_number):
            kept = [photo for photo in scan.photos if not photo.deleted]
            kept.sort(key=lambda item: item.order_in_scan)
            photos.extend(kept)
        return photos

    def photo_count(self) -> int:
        return len(self.active_photos())

    def review_count(self) -> int:
        return sum(1 for photo in self.active_photos() if photo.review_required)

    def next_scan_number(self) -> int:
        if not self.scans:
            return 1
        return max(scan.scan_number for scan in self.scans) + 1

    def find_scan(self, scan_id: str) -> Scan | None:
        for scan in self.scans:
            if scan.scan_id == scan_id:
                return scan
        return None

    def find_photo(self, photo_id: str) -> Photo | None:
        for scan in self.scans:
            for photo in scan.photos:
                if photo.photo_id == photo_id:
                    return photo
        return None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Collection:
        return cls(
            collection_id=data["collection_id"],
            collection_name=data["collection_name"],
            folder_name=data["folder_name"],
            work_dir=data["work_dir"],
            estimated_year=data.get("estimated_year"),
            notes=data.get("notes", ""),
            status=data.get("status", "in_progress"),
            created_at=data.get("created_at", utc_now()),
            updated_at=data.get("updated_at", utc_now()),
            export_path=data.get("export_path"),
            scans=[Scan.from_dict(item) for item in data.get("scans") or []],
        )
