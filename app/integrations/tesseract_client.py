from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np

from app.config.settings import AppSettings

logger = logging.getLogger(__name__)


class TesseractClient:
    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings
        self._ready: bool | None = None

    def available(self) -> bool:
        if self._ready is not None:
            return self._ready
        try:
            import pytesseract

            cmd = Path(self.settings.tesseract_cmd)
            if cmd.is_file():
                pytesseract.pytesseract.tesseract_cmd = str(cmd)
            pytesseract.get_tesseract_version()
            self._ready = True
        except Exception:
            logger.info("Tesseract is not available; OCR will be skipped.")
            self._ready = False
        return self._ready

    def read(self, image_bgr: np.ndarray) -> tuple[str, float | None]:
        if not self.available():
            return "", None
        import pytesseract

        rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        data = pytesseract.image_to_data(rgb, output_type=pytesseract.Output.DICT, config="--psm 6")
        texts: list[str] = []
        confidences: list[float] = []
        for text, conf in zip(data.get("text", []), data.get("conf", []), strict=False):
            piece = str(text).strip()
            try:
                score = float(conf)
            except (TypeError, ValueError):
                score = -1
            if piece and score >= 0:
                texts.append(piece)
                confidences.append(score)
        combined = " ".join(texts)
        mean_conf = sum(confidences) / len(confidences) if confidences else None
        return combined, mean_conf
