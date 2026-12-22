from __future__ import annotations

import logging
import subprocess
from pathlib import Path

from app.config.settings import AppSettings

logger = logging.getLogger(__name__)


class Naps2Error(RuntimeError):
    pass


class Naps2Client:
    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings

    def executable(self) -> Path:
        return Path(self.settings.naps2_console)

    def available(self) -> bool:
        return self.executable().is_file()

    def list_devices(self) -> list[str]:
        if not self.available():
            return []
        command = [
            str(self.executable()),
            "--listdevices",
            "--driver",
            self.settings.scanner_driver,
        ]
        result = self._run(command, timeout=60)
        lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
        return lines

    def scan(self, output_path: Path) -> Path:
        if not self.available():
            raise Naps2Error(
                "NAPS2 wurde nicht gefunden. Bitte NAPS2 installieren oder den Pfad in den Einstellungen setzen."
            )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if output_path.exists():
            raise Naps2Error(f"Zieldatei existiert bereits: {output_path}")
        command = [
            str(self.executable()),
            "--output",
            str(output_path),
            "--dpi",
            str(self.settings.dpi),
            "--bitdepth",
            self.settings.bitdepth,
            "--source",
            self.settings.source,
            "--pagesize",
            self.settings.page_size,
            "--disableocr",
            "--progress",
            "--verbose",
        ]
        if self.settings.naps2_profile.strip():
            command.extend(["--profile", self.settings.naps2_profile.strip()])
        else:
            command.append("--noprofile")
            command.extend(["--driver", self.settings.scanner_driver])
            if self.settings.scanner_device.strip():
                command.extend(["--device", self.settings.scanner_device.strip()])
        logger.info("Starting NAPS2: %s", command)
        result = self._run(command, timeout=self.settings.scan_timeout_seconds)
        if not output_path.exists():
            raise Naps2Error(
                "NAPS2 hat keine Datei erzeugt.\n"
                f"Exit-Code: {result.returncode}\n{result.stdout}\n{result.stderr}"
            )
        return output_path

    def _run(self, command: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise Naps2Error("Der Scanvorgang hat das Zeitlimit überschritten.") from exc
        except FileNotFoundError as exc:
            raise Naps2Error("NAPS2 konnte nicht gestartet werden.") from exc
        if result.returncode != 0:
            raise Naps2Error(
                "NAPS2-Fehler:\n"
                f"{result.stdout.strip()}\n{result.stderr.strip()}".strip()
            )
        return result
