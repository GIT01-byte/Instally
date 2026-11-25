"""
UiAdapter — мост между UI-agnostic бэкендом и PyQt6 UI.
Сигналы позволяют обновлять логи и прогресс без tkinter-виджетов.
"""

from PyQt6.QtCore import QObject, pyqtSignal


class UiAdapter(QObject):
    """Адаптер для передачи обновлений из бэкенда в Qt-сигналы."""

    log_updated = pyqtSignal(str)
    progress_updated = pyqtSignal(int)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)

    def set_log(self, text: str) -> None:
        """Передать новое сообщение лога в UI."""
        self.log_updated.emit(text)

    def set_progress(self, value: int) -> None:
        """Передать сырое значение прогресса в UI.

        Интерпретация (проценты или счётчик) — на стороне UI.
        """
        self.progress_updated.emit(value)
