"""TaskQueue — очередь задач с возможностью отмены и цветовой индикацией статусов."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import (
    QWidget,
    QListWidget,
    QListWidgetItem,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
)
from PyQt6.QtCore import pyqtSignal, Qt

from frontend.styles import (
    DANGER,
    SUCCESS,
    WARNING,
    FG_TEXT,
    FG_MUTED,
    CANCEL_BTN_WIDTH,
    CANCEL_BTN_HEIGHT,
    TASK_ITEM_HEIGHT,
)


class TaskItemWidget(QWidget):
    """Одна задача в очереди: заголовок + путь + кнопка «Отменить»."""

    cancel_clicked = pyqtSignal(str)

    def __init__(
        self, task_id: str, title: str, parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.task_id = task_id
        self.setMinimumHeight(TASK_ITEM_HEIGHT)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(8)

        # Основной статус
        self.label = QLabel(title)
        self.label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.label)

        # Путь установки (серый)
        self.path_label = QLabel("")
        self.path_label.setStyleSheet(f"color: {FG_MUTED}; font-size: 11px;")
        self.path_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        # stretch=1 растягивает лейбл пути, прижимая кнопку отмены вправо
        layout.addWidget(self.path_label, stretch=1)

        # Кнопка отмены
        self.cancel_btn = QPushButton("✖ Отменить")
        self.cancel_btn.setFixedSize(CANCEL_BTN_WIDTH, CANCEL_BTN_HEIGHT)
        self.cancel_btn.setStyleSheet(
            f"color: {DANGER}; background: transparent; font-size: 11px;"
        )
        self.cancel_btn.clicked.connect(self._on_cancel)
        layout.addWidget(self.cancel_btn)

    def _on_cancel(self) -> None:
        self.cancel_clicked.emit(self.task_id)

    def hide_cancel(self) -> None:
        self.cancel_btn.setVisible(False)

    def set_status_color(self, color: str) -> None:
        """Установить цвет текста статуса."""
        self.label.setStyleSheet(f"color: {color};")


class TaskQueue(QWidget):
    """Список задач. Испускает cancel_requested(task_id)."""

    cancel_requested = pyqtSignal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self) -> None:
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(6)

        self.list_widget = QListWidget()
        self.list_widget.setFrameShape(QFrame.Shape.NoFrame)
        self.list_widget.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.main_layout.addWidget(self.list_widget)

    def add_task(self, task_id: str, title: str) -> None:
        """Добавить задачу с готовым task_id."""
        item_widget = TaskItemWidget(task_id=task_id, title=title)
        item_widget.cancel_clicked.connect(self._on_cancel_clicked)

        list_item = QListWidgetItem(self.list_widget)
        list_item.setSizeHint(item_widget.sizeHint())
        self.list_widget.addItem(list_item)
        self.list_widget.setItemWidget(list_item, item_widget)

    def update_task(
        self, task_id: str, title: str, path: str = "", hide_cancel: bool = False
    ) -> None:
        """Обновить текст задачи, цвет, путь и (опционально) скрыть отмену."""
        for idx in range(self.list_widget.count()):
            item = self.list_widget.item(idx)
            widget = self.list_widget.itemWidget(item)
            if isinstance(widget, TaskItemWidget) and widget.task_id == task_id:
                widget.label.setText(title)

                # Обновляем отображение пути
                if path:
                    # Если путь слишком длинный, обрезаем его
                    display_path = path if len(path) < 40 else path[:37] + "..."
                    widget.path_label.setText(f"в {display_path}")
                else:
                    widget.path_label.setText("")

                # Обновляем цвет статуса
                if title.startswith(("❌", "⏹")):
                    widget.set_status_color(DANGER)
                elif title.startswith("✅"):
                    widget.set_status_color(SUCCESS)
                elif title.startswith("⚠️"):
                    widget.set_status_color(WARNING)
                else:
                    widget.set_status_color(FG_TEXT)

                if hide_cancel:
                    widget.hide_cancel()
                return

    def _on_cancel_clicked(self, task_id: str) -> None:
        self.cancel_requested.emit(task_id)

    def remove_task(self, task_id: str) -> None:
        for idx in range(self.list_widget.count()):
            item = self.list_widget.item(idx)
            widget = self.list_widget.itemWidget(item)
            if isinstance(widget, TaskItemWidget) and widget.task_id == task_id:
                self.list_widget.takeItem(idx)
                widget.deleteLater()
                return

    def clear_all(self) -> None:
        self.list_widget.clear()
