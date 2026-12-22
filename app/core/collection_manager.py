from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path

from app.config.settings import AppSettings
from app.core.filename_builder import build_filename
from app.core.metadata_writer import write_jpeg_with_metadata
from app.core.models import Collection, Photo, Scan, new_id, utc_now
from app.core.paths import sanitize_folder_name, unique_directory
from app.core.processing_pipeline import ProcessingPipeline
from app.core.session_store import SessionStore
from app.integrations.naps2_client import Naps2Client

logger = logging.getLogger(__name__)


class CollectionManager:
    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings
        self.store = SessionStore(settings.work_path())
        self.pipeline = ProcessingPipeline(settings)
        self.naps2 = Naps2Client(settings)

    def create_collection(self, name: str, estimated_year: int | None, notes: str) -> Collection:
        folder = sanitize_folder_name(name)
        work_root = self.settings.work_path()
        work_root.mkdir(parents=True, exist_ok=True)
        work_dir = unique_directory(work_root, f"{folder}_{new_id()[:8]}")
        for sub in ("scans", "extracted", "review", "logs"):
            (work_dir / sub).mkdir(parents=True, exist_ok=True)
        collection = Collection(
            collection_id=new_id(),
            collection_name=name.strip(),
            folder_name=folder,
            work_dir=str(work_dir),
            estimated_year=estimated_year,
            notes=notes.strip(),
        )
        self.store.save(collection)
        logger.info("Created collection %s in %s", collection.collection_name, work_dir)
        return collection

    def save(self, collection: Collection) -> None:
        self.store.save(collection)

    def open_sessions(self) -> list[Collection]:
        return self.store.list_open_sessions()

    def add_scan_from_file(self, collection: Collection, source: Path) -> Scan:
        work = Path(collection.work_dir)
        scan_number = collection.next_scan_number()
        suffix = source.suffix.lower() or f".{self.settings.raw_format}"
        dest = work / "scans" / f"scan_{scan_number:03d}{suffix}"
        if dest.exists():
            raise FileExistsError(dest)
        shutil.copy2(source, dest)
        scan = Scan(
            scan_id=new_id(),
            scan_number=scan_number,
            raw_scan_relpath=dest.relative_to(work).as_posix(),
        )
        collection.scans.append(scan)
        self.store.save(collection)
        self.pipeline.process_scan(collection, scan, detect_dates=False)
        self.store.save(collection)
        return scan

    def scan_with_naps2(self, collection: Collection) -> Scan:
        work = Path(collection.work_dir)
        scan_number = collection.next_scan_number()
        dest = work / "scans" / f"scan_{scan_number:03d}.{self.settings.raw_format}"
        self.naps2.scan(dest)
        scan = Scan(
            scan_id=new_id(),
            scan_number=scan_number,
            raw_scan_relpath=dest.relative_to(work).as_posix(),
        )
        collection.scans.append(scan)
        self.store.save(collection)
        self.pipeline.process_scan(collection, scan, detect_dates=False)
        self.store.save(collection)
        return scan

    def reprocess_scan(self, collection: Collection, scan_id: str) -> Scan:
        scan = collection.find_scan(scan_id)
        if scan is None:
            raise KeyError(scan_id)
        extract_dir = Path(collection.work_dir) / "extracted" / f"scan_{scan.scan_number:03d}"
        if extract_dir.exists():
            shutil.rmtree(extract_dir)
        scan.photos = []
        scan.status = "pending"
        self.pipeline.process_scan(collection, scan, detect_dates=False)
        self.store.save(collection)
        return scan

    def detect_dates_for_scan(self, collection: Collection, scan_id: str) -> Scan:
        scan = collection.find_scan(scan_id)
        if scan is None:
            raise KeyError(scan_id)
        self.pipeline.detect_dates_for_scan(collection, scan)
        self.store.save(collection)
        return scan

    def rotate_photo(self, collection: Collection, photo_id: str, degrees: int) -> Photo:
        import cv2

        photo = collection.find_photo(photo_id)
        if photo is None:
            raise KeyError(photo_id)
        path = Path(collection.work_dir) / photo.segment_relpath
        image = cv2.imread(str(path), cv2.IMREAD_COLOR)
        if image is None:
            raise FileNotFoundError(path)
        if degrees == 90:
            image = cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)
        elif degrees == 180:
            image = cv2.rotate(image, cv2.ROTATE_180)
        elif degrees == 270:
            image = cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)
        cv2.imwrite(str(path), image)
        photo.rotation_applied = (photo.rotation_applied + degrees) % 360
        photo.orientation_status = "manual"
        photo.review_required = False if not photo.warnings else photo.review_required
        self.store.save(collection)
        return photo

    def set_deleted(self, collection: Collection, photo_id: str, deleted: bool) -> None:
        photo = collection.find_photo(photo_id)
        if photo is None:
            raise KeyError(photo_id)
        photo.deleted = deleted
        self.store.save(collection)

    def add_manual_crop(self, collection: Collection, scan_id: str, image_bgr, bbox) -> Photo:
        import cv2

        scan = collection.find_scan(scan_id)
        if scan is None:
            raise KeyError(scan_id)
        x, y, w, h = [int(v) for v in bbox]
        crop = image_bgr[y : y + h, x : x + w]
        index = max((photo.order_in_scan for photo in scan.photos), default=0) + 1
        rel = Path("extracted") / f"scan_{scan.scan_number:03d}" / f"photo_{index:03d}_manual.png"
        dest = Path(collection.work_dir) / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(dest), crop)
        photo = Photo(
            photo_id=new_id(),
            scan_id=scan.scan_id,
            segment_relpath=rel.as_posix(),
            order_in_scan=index,
            orientation_status="manual",
            manual=True,
            bbox=[float(x), float(y), float(w), float(h)],
        )
        scan.photos.append(photo)
        self.store.save(collection)
        return photo

    def export_collection(self, collection: Collection) -> Path:
        export_root = self.settings.export_path()
        export_root.mkdir(parents=True, exist_ok=True)
        metadata_dir = export_root / "_metadata"
        metadata_dir.mkdir(parents=True, exist_ok=True)
        dest = unique_directory(export_root, collection.folder_name)
        tmp = dest.parent / f"{dest.name}.exporting"
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        photos = collection.active_photos()
        exported = []
        for sequence, photo in enumerate(photos, start=1):
            source = Path(collection.work_dir) / photo.segment_relpath
            filename = build_filename(collection, photo, sequence, len(photos))
            target = tmp / filename
            if target.exists():
                raise FileExistsError(target)
            write_jpeg_with_metadata(source, target, photo, self.settings.jpeg_quality)
            exported.append(
                {
                    "filename": filename,
                    "photo_id": photo.photo_id,
                    "scan_id": photo.scan_id,
                    "sequence": sequence,
                    "date_text_ocr": photo.date_text_ocr,
                    "date_normalized": photo.date_normalized,
                    "date_confidence": photo.date_confidence,
                    "date_source": "ocr_front" if photo.date_normalized else None,
                    "warnings": photo.warnings,
                    "manual": photo.manual,
                    "orientation_status": photo.orientation_status,
                }
            )
        sidecar = {
            "collection_id": collection.collection_id,
            "collection_name": collection.collection_name,
            "folder_name": dest.name,
            "estimated_year": collection.estimated_year,
            "notes": collection.notes,
            "created_at": collection.created_at,
            "exported_at": utc_now(),
            "scan_count": len(collection.scans),
            "photo_count": len(exported),
            "software": "analoge_photo_scanner",
            "photos": exported,
        }
        metadata_path = metadata_dir / f"{dest.name}.json"
        metadata_path.write_text(json.dumps(sidecar, indent=2, ensure_ascii=False), encoding="utf-8")
        if self.settings.archive_raw_scans:
            archive = metadata_dir / "raw_scans" / dest.name
            archive.mkdir(parents=True, exist_ok=True)
            for scan in collection.scans:
                src = Path(collection.work_dir) / scan.raw_scan_relpath
                if src.exists():
                    shutil.copy2(src, archive / src.name)
        tmp.rename(dest)
        collection.status = "exported"
        collection.export_path = str(dest)
        self.store.save(collection)
        logger.info("Exported collection to %s", dest)
        return dest
