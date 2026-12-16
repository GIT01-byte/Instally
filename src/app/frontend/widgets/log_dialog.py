"""Диалог журнала операций (технические логи)."""

from __future__ import annotations

from typing import Optional, Iterable

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPlainTextEdit,
    QPushButton,
    QWidget,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor


class LogDialog(QDialog):
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("LogDialog")
        self.setWindowTitle("Журнал операций — Instally")
        self.resize(760, 440)
        self.setMinimumSize(520, 320)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        self.view = QPlainTextEdit()
        self.view.setObjectName("LogView")
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(2000)
        self.view.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        layout.addWidget(self.view, 1)

        btns = QHBoxLayout()
        btns.setSpacing(8)

        self.clear_btn = QPushButton("Очистить лог")
        self.clear_btn.setObjectName("GhostBtn")
        self.clear_btn.clicked.connect(self.view.clear)
        btns.addWidget(self.clear_btn)

        btns.addStretch(1)

        close_btn = QPushButton("Закрыть")
        close_btn.setObjectName("SecondaryBtn")
        close_btn.clicked.connect(self.accept)
        btns.addWidget(close_btn)

        layout.addLayout(btns)

    def set_logs(self, logs: Iterable[str]) -> None:
        self.view.setPlainText("\n".join(logs))
        self.view.moveCursor(QTextCursor.MoveOperation.End)

    def append_log(self, text: str) -> None:
        self.view.appendPlainText(text)
        self.view.moveCursor(QTextCursor.MoveOperation.End)
