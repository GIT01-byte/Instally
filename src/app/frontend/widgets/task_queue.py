"""Панель очереди задач: компактное пустое состояние + список активных задач."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import (
    QFrame,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
)
from PyQt6.QtCore import pyqtSignal, Qt, QSize
from PyQt6.QtGui import QColor

from frontend.theme import (
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TEXT_MUTED,
    STATUS_SUCCESS,
    STATUS_WARNING,
    STATUS_ERROR,
    STATUS_INFO,
)
from frontend.widgets.elided_label import ElidedLabel


class TaskItemWidget(QWidget):
    cancel_clicked = pyqtSignal(str)

    def __init__(
        self, task_id: str, title: str, parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.task_id = task_id
        self.setObjectName("TaskItemWidget")
        self.setMinimumHeight(34)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(8)

        self.status_dot = QLabel("●")
        self.status_dot.setFixedWidth(12)
        self.status_dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_dot)

        self.title_label = ElidedLabel(title)
        self.title_label.setMinimumWidth(80)
        layout.addWidget(self.title_label, 1)

        self.path_label = ElidedLabel("")
        self.path_label.setObjectName("TaskPath")
        self.path_label.setVisible(False)
        layout.addWidget(self.path_label, 1)

        self.cancel_btn = QPushButton("✖ Отменить")
        self.cancel_btn.setObjectName("CancelTaskBtn")
        self.cancel_btn.setFixedSize(100, 28)
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.clicked.connect(lambda: self.cancel_clicked.emit(self.task_id))
        layout.addWidget(self.cancel_btn)

        self.update_content(title, "", False, None)

    def update_content(
        self,
        title: str,
        path: str = "",
        hide_cancel: bool = False,
        status: Optional[str] = None,
    ) -> None:
        self.title_label.setFullText(title)

        if status is None:
            if title.startswith("✅"):
                status = "success"
            elif title.startswith("⚠️"):
                status = "warning"
            elif title.startswith("❌") or title.startswith("⏹"):
                status = "error"
            elif title.startswith("⚙️"):
                status = "info"
            elif title.startswith("⏸"):
                status = "queued"
            else:
                status = "default"

        dot_map = {
            "success": STATUS_SUCCESS,
            "warning": STATUS_WARNING,
            "info": STATUS_INFO,
            "error": STATUS_ERROR,
            "queued": STATUS_WARNING,
            "default": TEXT_MUTED,
        }
        text_map = {
            "success": STATUS_SUCCESS,
            "warning": STATUS_WARNING,
            "info": STATUS_INFO,
            "error": STATUS_ERROR,
            "queued": STATUS_WARNING,
            "default": TEXT_PRIMARY,
        }
        self.status_dot.setStyleSheet(
            f"color: {dot_map.get(status, TEXT_MUTED)}; font-size: 11px;"
        )
        self.title_label.setStyleSheet(
            f"color: {text_map.get(status, TEXT_PRIMARY)}; font-size: 12px; font-weight: 500;"
        )

        if path:
            self.path_label.setFullText(f"в {path}")
            self.path_label.setVisible(True)
        else:
            self.path_label.setFullText("")
            self.path_label.setVisible(False)

        self.cancel_btn.setVisible(not hide_cancel)


class TaskQueue(QFrame):
    cancel_requested = pyqtSignal(str)
    clear_requested = pyqtSignal()
    content_changed = pyqtSignal(bool)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("TaskQueuePanel")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self._init_ui()
        self._update_empty_state()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(2)

        header = QHBoxLayout()
        header.setSpacing(8)

        self.title = QLabel("ОЧЕРЕДЬ ЗАДАЧ")
        self.title.setObjectName("QueueTitle")
        header.addWidget(self.title)

        self.count_label = QLabel("")
        self.count_label.setObjectName("MutedLabel")
        header.addWidget(self.count_label)

        header.addStretch(1)

        self.clear_btn = QPushButton("Очистить")
        self.clear_btn.setObjectName("GhostBtn")
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.clicked.connect(self.clear_requested.emit)
        header.addWidget(self.clear_btn)

        layout.addLayout(header)

        self.empty_label = QLabel("Нет активных задач")
        self.empty_label.setObjectName("MutedLabel")
        layout.addWidget(self.empty_label)

        self.list_widget = QListWidget()
        self.list_widget.setObjectName("TaskList")
        self.list_widget.setFrameShape(QFrame.Shape.NoFrame)
        self.list_widget.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.list_widget.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.list_widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list_widget.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        layout.addWidget(self.list_widget, 1)

    def _update_empty_state(self) -> None:
        has = self.list_widget.count() > 0
        self.empty_label.setVisible(not has)
        self.list_widget.setVisible(has)
        self.clear_btn.setVisible(has)
        self.count_label.setVisible(has)
        self.count_label.setText(f"{self.list_widget.count()} шт." if has else "")

        if has:
            self.setFixedHeight(190)
        else:
            self.setFixedHeight(48)

        self.content_changed.emit(has)

    def add_task(self, task_id: str, title: str) -> None:
        item_widget = TaskItemWidget(task_id, title)
        item_widget.cancel_clicked.connect(self.cancel_requested.emit)

        list_item = QListWidgetItem(self.list_widget)
        list_item.setSizeHint(QSize(0, 34))
        self.list_widget.addItem(list_item)
        self.list_widget.setItemWidget(list_item, item_widget)
        self._update_empty_state()

    def update_task(
        self, task_id: str, title: str, path: str = "", hide_cancel: bool = False
    ) -> None:
        for idx in range(self.list_widget.count()):
            item = self.list_widget.item(idx)
            widget = self.list_widget.itemWidget(item)
            if isinstance(widget, TaskItemWidget) and widget.task_id == task_id:
                widget.update_content(title, path, hide_cancel)
                return

    def remove_task(self, task_id: str) -> None:
        for idx in range(self.list_widget.count()):
            item = self.list_widget.item(idx)
            widget = self.list_widget.itemWidget(item)
            if isinstance(widget, TaskItemWidget) and widget.task_id == task_id:
                self.list_widget.takeItem(idx)
                widget.deleteLater()
                break
        self._update_empty_state()

    def clear_all(self) -> None:
        self.list_widget.clear()
        self._update_empty_state()
