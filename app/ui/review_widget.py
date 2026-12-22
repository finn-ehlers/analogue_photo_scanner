from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.core.models import Collection, Photo

WARNING_LABELS = {
    "unusually_small": "Sehr klein",
    "possibly_merged": "Evtl. mehrere Fotos",
    "unusual_aspect_ratio": "Ungewöhnliches Format",
    "touches_scan_border": "Am Scanrand",
    "empty_segment": "Leer",
    "no_photos_detected": "Nichts erkannt",
    "date_uncertain": "Datum unsicher",
}


class PhotoCard(QFrame):
    rotate = Signal(str, int)
    delete = Signal(str, bool)
    open_full = Signal(str)

    def __init__(self, collection: Collection, photo: Photo, sequence: int) -> None:
        super().__init__()
        self.photo = photo
        self.setObjectName("photoCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        path = Path(collection.work_dir) / photo.segment_relpath
        thumb = QLabel()
        thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if path.exists():
            pixmap = QPixmap(str(path)).scaled(
                220, 180, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            thumb.setPixmap(pixmap)
        else:
            thumb.setText("Datei fehlt")
        title = QLabel(f"{sequence:03d}")
        title.setObjectName("cardTitle")
        date_text = photo.date_normalized or "kein Datum"
        date = QLabel(f"{date_text} ({photo.date_confidence})")
        warn = QLabel(", ".join(WARNING_LABELS.get(item, item) for item in photo.warnings) or "OK")
        if photo.review_required:
            warn.setObjectName("warn")
        else:
            warn.setObjectName("ok")
        if photo.deleted:
            self.setDisabled(True)
        buttons = QHBoxLayout()
        for text, deg in (("↺", 270), ("↻", 90), ("180°", 180)):
            btn = QPushButton(text)
            btn.clicked.connect(lambda _, d=deg: self.rotate.emit(photo.photo_id, d))
            buttons.addWidget(btn)
        del_btn = QPushButton("Entfernen" if not photo.deleted else "Wiederherstellen")
        del_btn.clicked.connect(lambda: self.delete.emit(photo.photo_id, not photo.deleted))
        open_btn = QPushButton("Groß")
        open_btn.clicked.connect(lambda: self.open_full.emit(str(path)))
        layout = QVBoxLayout(self)
        layout.addWidget(thumb)
        layout.addWidget(title)
        layout.addWidget(date)
        layout.addWidget(warn)
        layout.addLayout(buttons)
        layout.addWidget(del_btn)
        layout.addWidget(open_btn)


class ReviewWidget(QWidget):
    rotate = Signal(str, int)
    delete = Signal(str, bool)

    def __init__(self) -> None:
        super().__init__()
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.container = QWidget()
        self.grid = QGridLayout(self.container)
        self.scroll.setWidget(self.container)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.scroll)

    def set_collection(self, collection: Collection | None) -> None:
        while self.grid.count():
            item = self.grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        if collection is None:
            return
        photos = []
        for scan in sorted(collection.scans, key=lambda item: item.scan_number):
            photos.extend(sorted(scan.photos, key=lambda item: item.order_in_scan))
        sequence = 0
        for index, photo in enumerate(photos):
            if not photo.deleted:
                sequence += 1
            shown = sequence if not photo.deleted else sequence
            card = PhotoCard(collection, photo, shown or 0)
            card.rotate.connect(self.rotate)
            card.delete.connect(self.delete)
            card.open_full.connect(self._open)
            self.grid.addWidget(card, index // 3, index % 3)

    def _open(self, path: str) -> None:
        from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout

        dialog = QDialog(self)
        dialog.setWindowTitle("Foto")
        label = QLabel()
        pixmap = QPixmap(path).scaled(
            1200, 900, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
        )
        label.setPixmap(pixmap)
        layout = QVBoxLayout(dialog)
        layout.addWidget(label)
        dialog.exec()
