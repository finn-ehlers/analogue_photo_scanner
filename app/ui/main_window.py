from __future__ import annotations

from pathlib import Path

import cv2
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app import APP_NAME, APP_VERSION
from app.config.settings import AppSettings, load_settings, save_settings
from app.core.collection_manager import CollectionManager
from app.core.logging_setup import configure_logging
from app.core.models import Collection
from app.ui.collection_dialog import CollectionDialog
from app.ui.resume_dialog import ResumeDialog
from app.ui.crop_dialog import CropDialog
from app.ui.review_widget import ReviewWidget
from app.ui.settings_dialog import SettingsDialog
from app.ui.workers import run_in_thread


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings: AppSettings = load_settings()
        Path(self.settings.work_dir).mkdir(parents=True, exist_ok=True)
        configure_logging(Path(self.settings.work_dir) / "logs")
        self.manager = CollectionManager(self.settings)
        self.collection: Collection | None = None
        self.busy = False
        self.pending_ocr = 0
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")
        self.resize(1180, 780)
        self._build_ui()
        self._refresh_home()
        self._offer_resume()

    def _build_ui(self) -> None:
        self.stack = QStackedWidget()
        self.home = QWidget()
        self.active = QWidget()
        self.stack.addWidget(self.home)
        self.stack.addWidget(self.active)

        home_layout = QVBoxLayout(self.home)
        title = QLabel("Analoge Fotos digitalisieren")
        title.setObjectName("hero")
        subtitle = QLabel("Ein Umschlag wird zu einem Ordner. Mehrere Scans gehören zur selben Sammlung.")
        subtitle.setWordWrap(True)
        self.home_status = QLabel()
        self.home_status.setObjectName("muted")
        new_btn = QPushButton("Neue Sammlung")
        new_btn.setObjectName("primary")
        new_btn.clicked.connect(self._new_collection)
        resume_btn = QPushButton("Offene Sammlung fortsetzen")
        resume_btn.clicked.connect(self._resume_collection)
        settings_btn = QPushButton("Einstellungen")
        settings_btn.clicked.connect(self._open_settings)
        home_layout.addStretch()
        home_layout.addWidget(title, alignment=Qt.AlignmentFlag.AlignCenter)
        home_layout.addWidget(subtitle, alignment=Qt.AlignmentFlag.AlignCenter)
        home_layout.addWidget(self.home_status, alignment=Qt.AlignmentFlag.AlignCenter)
        home_layout.addSpacing(16)
        for btn in (new_btn, resume_btn, settings_btn):
            home_layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)
        home_layout.addStretch()

        self.name_label = QLabel()
        self.name_label.setObjectName("hero")
        self.meta_label = QLabel()
        self.meta_label.setObjectName("muted")
        self.scan_btn = QPushButton("Scan starten")
        self.scan_btn.setObjectName("primary")
        self.import_btn = QPushButton("Scan-Datei importieren")
        self.reprocess_btn = QPushButton("Letzten Scan erneut verarbeiten")
        self.manual_btn = QPushButton("Foto manuell ausschneiden")
        self.finish_btn = QPushButton("Sammlung abschließen")
        self.pause_btn = QPushButton("Pausieren")
        self.ocr_toggle = QCheckBox("Datumserkennung")
        self.ocr_toggle.setChecked(self.settings.ocr_enabled)
        self.scan_btn.clicked.connect(self._start_scan)
        self.import_btn.clicked.connect(self._import_scan)
        self.reprocess_btn.clicked.connect(self._reprocess)
        self.manual_btn.clicked.connect(self._manual_crop)
        self.finish_btn.clicked.connect(self._finalize)
        self.pause_btn.clicked.connect(self._pause)
        self.ocr_toggle.toggled.connect(self._set_ocr_enabled)
        actions = QHBoxLayout()
        actions.addWidget(self.ocr_toggle)
        for btn in (self.scan_btn, self.import_btn, self.reprocess_btn, self.manual_btn, self.finish_btn, self.pause_btn):
            actions.addWidget(btn)
        self.review = ReviewWidget()
        self.review.rotate.connect(self._rotate)
        self.review.delete.connect(self._delete)
        active_layout = QVBoxLayout(self.active)
        active_layout.addWidget(self.name_label)
        active_layout.addWidget(self.meta_label)
        active_layout.addLayout(actions)
        active_layout.addWidget(self.review)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.addWidget(self.stack)
        self.setCentralWidget(container)
        self.setStatusBar(QStatusBar())
        self._apply_style()

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow { background: #f6f3ee; }
            QLabel#hero { font-size: 28px; font-weight: 600; color: #2b2118; }
            QLabel#muted { color: #6b5e52; font-size: 14px; }
            QLabel#cardTitle { font-weight: 600; }
            QLabel#warn { color: #9a3412; }
            QLabel#ok { color: #3f6b4b; }
            QPushButton { padding: 8px 14px; border-radius: 8px; background: #efe7dc; border: 1px solid #d9cdbe; }
            QPushButton#primary { background: #8b3a2a; color: white; border: none; min-width: 220px; padding: 12px; font-size: 15px; }
            QFrame#photoCard { background: white; border: 1px solid #e4d9cc; border-radius: 10px; padding: 8px; }
            """
        )

    def _refresh_home(self) -> None:
        naps = "NAPS2 gefunden" if Path(self.settings.naps2_console).is_file() else "NAPS2 nicht gefunden – Import nutzen"
        self.home_status.setText(
            f"Ziel: {self.settings.export_dir}\nScanner: {self.settings.scanner_device or 'nicht gewählt'} · {naps}"
        )

    def _offer_resume(self) -> None:
        open_sessions = self.manager.open_sessions()
        if not open_sessions:
            return
        names = ", ".join(item.collection_name for item in open_sessions[:3])
        answer = QMessageBox.question(
            self,
            "Offene Sammlungen",
            f"Es gibt unterbrochene Sammlungen: {names}\nJetzt fortsetzen?",
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._choose_resume(open_sessions)

    def _new_collection(self) -> None:
        dialog = CollectionDialog(self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        name, year, notes = dialog.values()
        if not name:
            QMessageBox.warning(self, "Sammlung", "Bitte einen Namen eingeben.")
            return
        collection = self.manager.create_collection(name, year, notes)
        self._set_collection(collection)

    def _resume_collection(self) -> None:
        sessions = self.manager.open_sessions()
        if not sessions:
            QMessageBox.information(self, "Fortsetzen", "Keine offenen Sammlungen gefunden.")
            return
        self._choose_resume(sessions)

    def _choose_resume(self, sessions: list[Collection]) -> None:
        if len(sessions) == 1:
            self._set_collection(sessions[0])
            return
        dialog = ResumeDialog(sessions, self)
        if dialog.exec() == dialog.DialogCode.Accepted and dialog.selected():
            self._set_collection(dialog.selected())

    def _set_collection(self, collection: Collection) -> None:
        self.collection = collection
        self.stack.setCurrentWidget(self.active)
        self._refresh_active()

    def _refresh_active(self) -> None:
        if self.collection is None:
            return
        col = self.collection
        year = f" · ca. {col.estimated_year}" if col.estimated_year else ""
        failed = sum(1 for scan in col.scans if scan.status == "failed" or scan.error_message)
        self.name_label.setText(col.collection_name)
        self.meta_label.setText(
            f"{len(col.scans)} Scan(s) · {col.photo_count()} Fotos · {col.review_count()} mit Prüfbedarf"
            f"{year} · Arbeit: {col.work_dir}"
            + (f" · Hinweise: {failed}" if failed else "")
        )
        self.review.set_collection(col)
        enabled = not self.busy
        for btn in (self.scan_btn, self.import_btn, self.reprocess_btn, self.manual_btn, self.finish_btn, self.pause_btn):
            btn.setEnabled(enabled)
        self.reprocess_btn.setEnabled(enabled and bool(col.scans))
        self.manual_btn.setEnabled(enabled and bool(col.scans))
        self.finish_btn.setEnabled(enabled and col.photo_count() > 0 and self.pending_ocr == 0)

    def _set_busy(self, message: str) -> None:
        self.busy = True
        self.statusBar().showMessage(message)
        self._refresh_active()

    def _clear_busy(self) -> None:
        self.busy = False
        self.statusBar().clearMessage()
        self._refresh_active()

    def _guard_busy(self) -> bool:
        if self.busy:
            QMessageBox.information(self, "Bitte warten", "Es läuft noch eine Verarbeitung.")
            return True
        return False

    def _start_scan(self) -> None:
        if self.collection is None or self._guard_busy():
            return
        self._set_busy("Scanner läuft … Fotos auflegen und am Gerät nicht bewegen.")
        run_in_thread(self, self.manager.scan_with_naps2, self._on_scan_done, self._on_fail, self.collection)

    def _import_scan(self) -> None:
        if self.collection is None or self._guard_busy():
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Scan importieren",
            "",
            "Bilder (*.png *.jpg *.jpeg *.tif *.tiff *.bmp)",
        )
        if not path:
            return
        self._set_busy("Scan wird verarbeitet …")
        run_in_thread(self, self.manager.add_scan_from_file, self._on_scan_done, self._on_fail, self.collection, Path(path))

    def _on_scan_done(self, scan) -> None:
        self._clear_busy()
        if scan.error_message:
            QMessageBox.warning(self, "Verarbeitung", scan.error_message)
        else:
            self.statusBar().showMessage(f"Scan {scan.scan_number}: {len([p for p in scan.photos if not p.deleted])} Foto(s)", 5000)
            if self.settings.ocr_enabled:
                self.pending_ocr += 1
                self.statusBar().showMessage("Datumserkennung läuft im Hintergrund – weiterer Scan möglich.", 5000)
                run_in_thread(
                    self,
                    self.manager.detect_dates_for_scan,
                    self._on_ocr_done,
                    self._on_ocr_fail,
                    self.collection,
                    scan.scan_id,
                )
        self._refresh_active()

    def _on_ocr_done(self, scan) -> None:
        self.pending_ocr = max(0, self.pending_ocr - 1)
        self._refresh_active()
        self.statusBar().showMessage(f"Datumserkennung für Scan {scan.scan_number} abgeschlossen.", 4000)

    def _on_ocr_fail(self, message: str) -> None:
        self.pending_ocr = max(0, self.pending_ocr - 1)
        self._refresh_active()
        self.statusBar().showMessage(f"Datumserkennung fehlgeschlagen: {message}", 6000)

    def _set_ocr_enabled(self, enabled: bool) -> None:
        self.settings.ocr_enabled = enabled
        save_settings(self.settings)
        message = "Datumserkennung aktiviert – sie läuft nach jedem Scan im Hintergrund." if enabled else "Datumserkennung deaktiviert."
        self.statusBar().showMessage(message, 4000)

    def _on_fail(self, message: str) -> None:
        self._clear_busy()
        QMessageBox.critical(self, "Fehler", message)

    def _reprocess(self) -> None:
        if self.collection is None or not self.collection.scans or self._guard_busy():
            return
        last = max(self.collection.scans, key=lambda item: item.scan_number)
        self._set_busy("Letzter Scan wird erneut segmentiert …")
        run_in_thread(self, self.manager.reprocess_scan, self._on_scan_done, self._on_fail, self.collection, last.scan_id)

    def _manual_crop(self) -> None:
        if self.collection is None or not self.collection.scans:
            return
        last = max(self.collection.scans, key=lambda item: item.scan_number)
        raw = Path(self.collection.work_dir) / last.raw_scan_relpath
        dialog = CropDialog(str(raw), self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        rect = dialog.crop_rect_original()
        if rect is None:
            QMessageBox.warning(self, "Zuschnitt", "Bitte ein Rechteck aufziehen.")
            return
        image = cv2.imread(str(raw), cv2.IMREAD_COLOR)
        self.manager.add_manual_crop(self.collection, last.scan_id, image, rect)
        self._refresh_active()

    def _rotate(self, photo_id: str, degrees: int) -> None:
        if self.collection is None:
            return
        self.manager.rotate_photo(self.collection, photo_id, degrees)
        self._refresh_active()

    def _delete(self, photo_id: str, deleted: bool) -> None:
        if self.collection is None:
            return
        self.manager.set_deleted(self.collection, photo_id, deleted)
        self._refresh_active()

    def _finalize(self) -> None:
        if self.collection is None or self._guard_busy():
            return
        if self.pending_ocr:
            QMessageBox.information(self, "Bitte warten", "Die Datumserkennung läuft noch. Der Export ist danach möglich.")
            return
        col = self.collection
        review = col.review_count()
        dated = sum(1 for photo in col.active_photos() if photo.date_confidence == "high")
        message = (
            f"{len(col.scans)} Scan(s), {col.photo_count()} Foto(s).\n"
            f"Mit erkanntem Datum: {dated}\n"
            f"Ohne Datum: {col.photo_count() - dated}\n"
            f"Noch ungeprüft: {review}\n\n"
            f"Export nach:\n{self.settings.export_dir}"
        )
        if review:
            message += "\n\nEs gibt ungeprüfte Warnungen. Trotzdem exportieren?"
        answer = QMessageBox.question(self, "Sammlung abschließen", message)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._set_busy("Sammlung wird exportiert …")
        run_in_thread(self, self.manager.export_collection, self._on_exported, self._on_fail, col)

    def _on_exported(self, dest: Path) -> None:
        self._clear_busy()
        QMessageBox.information(self, "Fertig", f"Sammlung liegt unter:\n{dest}")
        self.collection = None
        self.stack.setCurrentWidget(self.home)
        self._refresh_home()

    def _pause(self) -> None:
        if self.collection is None:
            return
        self.collection.status = "paused"
        self.manager.save(self.collection)
        QMessageBox.information(self, "Pausiert", "Die Sammlung kann später fortgesetzt werden.")
        self.collection = None
        self.stack.setCurrentWidget(self.home)
        self._refresh_home()

    def _open_settings(self) -> None:
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec() == dialog.DialogCode.Accepted:
            self.settings = load_settings()
            self.manager = CollectionManager(self.settings)
            self._refresh_home()
