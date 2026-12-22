from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.config.settings import AppSettings, save_settings
from app.integrations.naps2_client import Naps2Client


class SettingsDialog(QDialog):
    def __init__(self, settings: AppSettings, parent=None) -> None:
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Einstellungen")
        self.setMinimumWidth(560)
        self.work_edit = self._path_row(settings.work_dir, directory=True)
        self.export_edit = self._path_row(settings.export_dir, directory=True)
        self.naps_edit = self._path_row(settings.naps2_console, directory=False)
        self.tess_edit = self._path_row(settings.tesseract_cmd, directory=False)
        self.driver = QComboBox()
        self.driver.addItems(["wia", "twain"])
        self.driver.setCurrentText(settings.scanner_driver)
        self.device = QLineEdit(settings.scanner_device)
        self.profile = QLineEdit(settings.naps2_profile)
        refresh = QPushButton("Geräte laden")
        refresh.clicked.connect(self._load_devices)
        device_row = QHBoxLayout()
        device_row.addWidget(self.device)
        device_row.addWidget(refresh)
        self.dpi = QSpinBox()
        self.dpi.setRange(150, 1200)
        self.dpi.setValue(settings.dpi)
        self.page_size = QComboBox()
        self.page_size.addItems(["a4", "letter", "legal", "a3"])
        self.page_size.setCurrentText(settings.page_size)
        self.jpeg = QSpinBox()
        self.jpeg.setRange(70, 100)
        self.jpeg.setValue(settings.jpeg_quality)
        self.archive = QCheckBox("Rohscans beim Export archivieren")
        self.archive.setChecked(settings.archive_raw_scans)
        form = QFormLayout()
        form.addRow("Arbeitsverzeichnis", self.work_edit)
        form.addRow("Export / NAS", self.export_edit)
        form.addRow("NAPS2.Console.exe", self.naps_edit)
        form.addRow("Tesseract", self.tess_edit)
        form.addRow("Treiber", self.driver)
        form.addRow("Scanner", device_row)
        form.addRow("NAPS2-Profil (optional)", self.profile)
        form.addRow("DPI", self.dpi)
        form.addRow("Scanfläche", self.page_size)
        form.addRow("JPEG-Qualität", self.jpeg)
        form.addRow(self.archive)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _path_row(self, value: str, directory: bool) -> QLineEdit:
        edit = QLineEdit(value)
        button = QPushButton("…")
        button.setFixedWidth(32)

        def choose() -> None:
            if directory:
                path = QFileDialog.getExistingDirectory(self, "Ordner wählen", edit.text())
            else:
                path, _ = QFileDialog.getOpenFileName(self, "Datei wählen", edit.text())
            if path:
                edit.setText(path)

        button.clicked.connect(choose)
        wrap = QHBoxLayout()
        wrap.setContentsMargins(0, 0, 0, 0)
        wrap.addWidget(edit)
        wrap.addWidget(button)
        container = QWidget()
        container.setLayout(wrap)
        container._edit = edit  # type: ignore[attr-defined]
        return container

    def _text(self, widget) -> str:
        return widget._edit.text().strip() if hasattr(widget, "_edit") else widget.text().strip()

    def _load_devices(self) -> None:
        self.settings.naps2_console = self._text(self.naps_edit)
        self.settings.scanner_driver = self.driver.currentText()
        try:
            devices = Naps2Client(self.settings).list_devices()
        except Exception as exc:
            QMessageBox.warning(self, "Scanner", str(exc))
            return
        if not devices:
            QMessageBox.information(self, "Scanner", "Keine Geräte gefunden. Ist NAPS2 installiert und der Scanner angeschlossen?")
            return
        self.device.setText(devices[0])
        QMessageBox.information(self, "Scanner", "Gefundene Geräte:\n" + "\n".join(devices))

    def _save(self) -> None:
        self.settings.work_dir = self._text(self.work_edit)
        self.settings.export_dir = self._text(self.export_edit)
        self.settings.naps2_console = self._text(self.naps_edit)
        self.settings.tesseract_cmd = self._text(self.tess_edit)
        self.settings.scanner_driver = self.driver.currentText()
        self.settings.scanner_device = self.device.text().strip()
        self.settings.naps2_profile = self.profile.text().strip()
        self.settings.dpi = self.dpi.value()
        self.settings.page_size = self.page_size.currentText()
        self.settings.jpeg_quality = self.jpeg.value()
        self.settings.archive_raw_scans = self.archive.isChecked()
        Path(self.settings.work_dir).mkdir(parents=True, exist_ok=True)
        Path(self.settings.export_dir).mkdir(parents=True, exist_ok=True)
        save_settings(self.settings)
        self.accept()
