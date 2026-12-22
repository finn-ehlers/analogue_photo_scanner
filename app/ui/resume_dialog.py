from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QListWidget, QVBoxLayout

from app.core.models import Collection


class ResumeDialog(QDialog):
    def __init__(self, collections: list[Collection], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Sammlung fortsetzen")
        self._collections = collections
        self.list = QListWidget()
        for item in collections:
            extra = f" · {item.photo_count()} Fotos · {len(item.scans)} Scan(s)"
            self.list.addItem(f"{item.collection_name}{extra}")
        if collections:
            self.list.setCurrentRow(0)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.list)
        layout.addWidget(buttons)

    def selected(self) -> Collection | None:
        row = self.list.currentRow()
        if row < 0:
            return None
        return self._collections[row]
