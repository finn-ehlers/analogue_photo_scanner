from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, QThread, Signal


class TaskWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)
    progress = Signal(str)

    def __init__(self, fn: Callable, *args) -> None:
        super().__init__()
        self._fn = fn
        self._args = args

    def run(self) -> None:
        try:
            result = self._fn(*self._args)
            self.finished.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))


def run_in_thread(parent, fn: Callable, on_done, on_fail, *args) -> QThread:
    thread = QThread(parent)
    worker = TaskWorker(fn, *args)
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    worker.finished.connect(on_done)
    worker.failed.connect(on_fail)
    worker.finished.connect(thread.quit)
    worker.failed.connect(thread.quit)
    worker.finished.connect(worker.deleteLater)
    worker.failed.connect(worker.deleteLater)
    thread.finished.connect(thread.deleteLater)
    thread.start()
    threads = getattr(parent, "_background_threads", [])
    threads.append((thread, worker))
    parent._background_threads = threads

    def remove_thread() -> None:
        if (thread, worker) in parent._background_threads:
            parent._background_threads.remove((thread, worker))

    thread.finished.connect(remove_thread)
    return thread
