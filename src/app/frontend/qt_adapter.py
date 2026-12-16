"""UiAdapter — мост между бэкендом и Qt UI."""

from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal


class UiAdapter(QObject):
    log_updated = pyqtSignal(str)
    progress_updated = pyqtSignal(int)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)

    def set_log(self, text: str) -> None:
        self.log_updated.emit(text)

    def set_progress(self, value: int) -> None:
        self.progress_updated.emit(value)
