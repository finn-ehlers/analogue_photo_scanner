from __future__ import annotations

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QPixmap, QPainter, QPen, QColor
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout


class CropLabel(QLabel):
    def __init__(self) -> None:
        super().__init__()
        self.origin = None
        self.current = QRect()
        self.setMouseTracking(True)

    def mousePressEvent(self, event) -> None:
        self.origin = event.position().toPoint()
        self.current = QRect(self.origin, self.origin)
        self.update()

    def mouseMoveEvent(self, event) -> None:
        if self.origin is None:
            return
        self.current = QRect(self.origin, event.position().toPoint()).normalized()
        self.update()

    def mouseReleaseEvent(self, event) -> None:
        if self.origin is None:
            return
        self.current = QRect(self.origin, event.position().toPoint()).normalized()
        self.origin = None
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self.current.isNull():
            return
        painter = QPainter(self)
        painter.setPen(QPen(QColor("#f4c430"), 2, Qt.PenStyle.DashLine))
        painter.drawRect(self.current)


class CropDialog(QDialog):
    def __init__(self, image_path: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Foto manuell ausschneiden")
        self.image_path = image_path
        self.label = CropLabel()
        pixmap = QPixmap(image_path)
        self._original = pixmap
        scaled = pixmap.scaled(1100, 800, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self._shown = scaled
        self.label.setPixmap(scaled)
        self.label.setFixedSize(scaled.size())
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        layout.addWidget(buttons)

    def crop_rect_original(self) -> tuple[int, int, int, int] | None:
        rect = self.label.current
        if rect.isNull() or rect.width() < 8 or rect.height() < 8:
            return None
        sx = self._original.width() / self._shown.width()
        sy = self._original.height() / self._shown.height()
        x = int(rect.x() * sx)
        y = int(rect.y() * sy)
        w = int(rect.width() * sx)
        h = int(rect.height() * sy)
        return x, y, w, h
