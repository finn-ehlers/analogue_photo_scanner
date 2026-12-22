from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QCheckBox,
)


class CollectionDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Neue Sammlung")
        self.setMinimumWidth(420)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("z. B. Urlaub 1994")
        self.year_enabled = QCheckBox("Geschätztes Aufnahmejahr")
        self.year_spin = QSpinBox()
        self.year_spin.setRange(1900, 2035)
        self.year_spin.setValue(1990)
        self.year_spin.setEnabled(False)
        self.year_enabled.toggled.connect(self.year_spin.setEnabled)
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Optionale Notiz zum Umschlag")
        self.notes_edit.setFixedHeight(80)
        form = QFormLayout()
        form.addRow("Name", self.name_edit)
        form.addRow(self.year_enabled, self.year_spin)
        form.addRow("Notiz", self.notes_edit)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self) -> tuple[str, int | None, str]:
        year = self.year_spin.value() if self.year_enabled.isChecked() else None
        return self.name_edit.text().strip(), year, self.notes_edit.toPlainText().strip()
