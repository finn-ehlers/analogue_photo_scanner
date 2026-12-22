from __future__ import annotations

import logging
from pathlib import Path

import cv2

from app.config.settings import AppSettings
from app.core.models import Collection, Photo, Scan, new_id
from app.image.date_stamp import DateResult, crop_stamp_regions, parse_date_from_text, preprocess_variants
from app.image.orientation import maybe_osd_rotate
from app.image.photo_splitter import split_photos
from app.image.quality_checks import assess_region
from app.integrations.tesseract_client import TesseractClient

logger = logging.getLogger(__name__)


class ProcessingPipeline:
    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings
        self.tesseract = TesseractClient(settings)

    def process_scan(self, collection: Collection, scan: Scan, detect_dates: bool = True) -> Scan:
        work = Path(collection.work_dir)
        raw_path = work / scan.raw_scan_relpath
        image = cv2.imread(str(raw_path), cv2.IMREAD_COLOR)
        if image is None:
            scan.status = "failed"
            scan.error_message = f"Rohscan konnte nicht gelesen werden: {raw_path}"
            return scan
        regions = split_photos(image)
        extract_dir = work / "extracted" / f"scan_{scan.scan_number:03d}"
        extract_dir.mkdir(parents=True, exist_ok=True)
        photos: list[Photo] = []
        if not regions:
            scan.status = "processed"
            scan.error_message = "Keine Fotos erkannt. Rohscan bleibt erhalten – manuell ausschneiden oder erneut verarbeiten."
            scan.photos = []
            logger.warning("No photos detected in %s", raw_path)
            return scan
        ocr_ready = detect_dates and self.settings.ocr_enabled and self.tesseract.available()
        for index, region in enumerate(regions, start=1):
            oriented, orientation_status, rotation = maybe_osd_rotate(region.image, ocr_ready)
            warnings = assess_region(region, image.shape)
            if ocr_ready:
                date_result = self._detect_date(oriented, collection.estimated_year)
            else:
                date_result = DateResult("", None, "none")
            if date_result.confidence == "medium":
                warnings.append("date_uncertain")
            review = bool(warnings) or orientation_status == "uncertain" or date_result.confidence == "medium"
            relpath = Path("extracted") / f"scan_{scan.scan_number:03d}" / f"photo_{index:03d}.png"
            out_path = work / relpath
            cv2.imwrite(str(out_path), oriented)
            photos.append(
                Photo(
                    photo_id=new_id(),
                    scan_id=scan.scan_id,
                    segment_relpath=relpath.as_posix(),
                    order_in_scan=index,
                    date_text_ocr=date_result.raw_text or None,
                    date_normalized=date_result.normalized,
                    date_confidence=date_result.confidence,
                    ocr_raw_confidence=date_result.ocr_confidence,
                    orientation_status=orientation_status,
                    review_required=review,
                    warnings=warnings,
                    rotation_applied=rotation,
                    bbox=list(region.bbox),
                )
            )
            logger.info("Extracted photo %s from scan %s", relpath, scan.scan_number)
        scan.photos = photos
        scan.status = "processed"
        scan.error_message = None
        return scan

    def detect_dates_for_scan(self, collection: Collection, scan: Scan) -> Scan:
        """Run OCR separately, so scanning and segmentation stay responsive."""
        if not self.settings.ocr_enabled or not self.tesseract.available():
            return scan
        work = Path(collection.work_dir)
        for photo in scan.photos:
            if not self.settings.ocr_enabled:
                break
            image = cv2.imread(str(work / photo.segment_relpath), cv2.IMREAD_COLOR)
            if image is None:
                continue
            result = self._detect_date(image, collection.estimated_year)
            photo.date_text_ocr = result.raw_text or None
            photo.date_normalized = result.normalized
            photo.date_confidence = result.confidence
            photo.ocr_raw_confidence = result.ocr_confidence
            if result.confidence == "medium" and "date_uncertain" not in photo.warnings:
                photo.warnings.append("date_uncertain")
                photo.review_required = True
        return scan

    def _detect_date(self, image_bgr, estimated_year: int | None):
        from app.image.date_stamp import DateResult

        if not self.tesseract.available():
            return DateResult("", None, "none")
        best = DateResult("", None, "none")
        best_conf = -1.0
        for region in crop_stamp_regions(image_bgr):
            for variant in preprocess_variants(region):
                bgr = cv2.cvtColor(variant, cv2.COLOR_GRAY2BGR)
                text, conf = self.tesseract.read(bgr)
                parsed = parse_date_from_text(text, estimated_year, self.settings)
                parsed.ocr_confidence = conf
                rank = {"high": 3, "medium": 2, "none": 0, "low": 1}.get(parsed.confidence, 0)
                score = rank * 100 + (conf or 0)
                if parsed.normalized and score > best_conf:
                    best = parsed
                    best_conf = score
        if best.confidence == "high" and (best.ocr_confidence or 0) < self.settings.ocr_high_confidence:
            if (best.ocr_confidence or 0) >= self.settings.ocr_medium_confidence:
                best.confidence = "medium"
            else:
                best.confidence = "none"
                best.normalized = None
        return best
