from __future__ import annotations

import json
import logging
import threading
from pathlib import Path

from app.core.models import Collection, utc_now
from app.core.paths import atomic_write_text

logger = logging.getLogger(__name__)


class SessionStore:
    def __init__(self, work_root: Path) -> None:
        self.work_root = work_root
        self.work_root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()

    def session_path(self, collection: Collection) -> Path:
        return Path(collection.work_dir) / "session.json"

    def save(self, collection: Collection) -> None:
        with self._lock:
            collection.updated_at = utc_now()
            path = self.session_path(collection)
            atomic_write_text(path, json.dumps(collection.to_dict(), indent=2, ensure_ascii=False))
        logger.info("Session saved: %s", path)

    def load(self, session_file: Path) -> Collection:
        data = json.loads(session_file.read_text(encoding="utf-8"))
        return Collection.from_dict(data)

    def list_open_sessions(self) -> list[Collection]:
        found: list[Collection] = []
        if not self.work_root.exists():
            return found
        for session_file in self.work_root.glob("*/session.json"):
            try:
                collection = self.load(session_file)
            except Exception:
                logger.exception("Could not read session %s", session_file)
                continue
            if collection.status in {"in_progress", "paused"}:
                found.append(collection)
        found.sort(key=lambda item: item.updated_at, reverse=True)
        return found
