"""AppCard — карточка ПО с состояниями Default / Queued / Installing / Installed / Error."""

from __future__ import annotations

from typing import Optional, Any

from PyQt6.QtWidgets import (
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QSizePolicy,
)
from PyQt6.QtCore import pyqtSignal, Qt, QSize
from PyQt6.QtGui import QColor, QPalette

from frontend.theme import (
    BG_SURFACE,
    BG_SURFACE_HOVER,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TEXT_MUTED,
    STATUS_SUCCESS,
    STATUS_WARNING,
    STATUS_ERROR,
    STATUS_INFO,
)
from frontend.icons import make_app_icon
from frontend.widgets.elided_label import ElidedLabel


def _normalize_app(app: Any) -> dict:
    if isinstance(app, dict):
        return {
            "name": str(app.get("name", "")),
            "desc": str(app.get("desc", "")),
            "package": str(app.get("package", app.get("pkg", "")) or ""),
            "winget": str(app.get("winget", app.get("winget_pkg", "")) or ""),
            "snap": str(app.get("snap", app.get("snap_pkg", "")) or ""),
            "snap_classic": bool(
                app.get("snap_classic", app.get("is_snap_classic", False))
            ),
            "download_url": str(app.get("download_url", "") or ""),
            "category": str(app.get("category", "") or ""),
        }
    if isinstance(app, tuple):
        padded = list(app) + [""] * (7 - len(app))
        name, desc, pkg, winget, snap, snap_classic, download_url = padded[:7]
        return {
            "name": str(name),
            "desc": str(desc),
            "package": str(pkg or ""),
            "winget": str(winget or ""),
            "snap": str(snap or ""),
            "snap_classic": bool(snap_classic),
            "download_url": str(download_url or ""),
            "category": "",
        }
    return {
        "name": str(app),
        "desc": "",
        "package": "",
        "winget": "",
        "snap": "",
        "snap_classic": False,
        "download_url": "",
        "category": "",
    }


def _short_desc(text: str, limit: int = 120) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


class AppCard(QFrame):
    install_requested = pyqtSignal(dict)

    def __init__(self, app_data: Any, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.app_data = _normalize_app(app_data)
        self._state = "default"
        self._message = ""

        self.setObjectName("AppCard")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setMinimumWidth(220)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._build_ui()
        self.set_state("default")

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        top = QHBoxLayout()
        top.setSpacing(10)

        self.icon_label = QLabel()
        self.icon_label.setFixedSize(28, 28)
        self.icon_label.setPixmap(
            make_app_icon(self.app_data["name"], self.app_data["category"], 28).pixmap(
                QSize(28, 28)
            )
        )
        top.addWidget(self.icon_label)

        self.title_label = ElidedLabel(self.app_data["name"])
        self.title_label.setObjectName("CardTitle")
        self.title_label.setToolTip(self.app_data["name"])
        top.addWidget(self.title_label, 1)

        root.addLayout(top)

        self.desc_label = QLabel(_short_desc(self.app_data["desc"]))
        self.desc_label.setObjectName("CardDesc")
        self.desc_label.setWordWrap(True)
        self.desc_label.setMaximumHeight(38)
        self.desc_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )
        root.addWidget(self.desc_label)

        root.addStretch(1)

        bottom = QHBoxLayout()
        bottom.setSpacing(8)

        self.status_label = QLabel("")
        self.status_label.setObjectName("CardStatus")
        bottom.addWidget(self.status_label, 1)

        self.action_btn = QPushButton("Установить")
        self.action_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.action_btn.setFixedHeight(32)
        self.action_btn.setMinimumWidth(112)
        self.action_btn.clicked.connect(self._on_click)
        bottom.addWidget(self.action_btn)

        root.addLayout(bottom)

    @staticmethod
    def _repolish(widget: QWidget) -> None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()

    def _set_button_style(self, object_name: str, text: str, enabled: bool) -> None:
        self.action_btn.setText(text)
        self.action_btn.setEnabled(enabled)
        if self.action_btn.objectName() != object_name:
            self.action_btn.setObjectName(object_name)
            self._repolish(self.action_btn)

    def set_state(self, state: str, message: Optional[str] = None) -> None:
        self._state = state
        self._message = message or ""

        if state == "default":
            self.status_label.setText("")
            self.status_label.setStyleSheet(f"color: {TEXT_MUTED};")
            self._set_button_style("AccentSoftBtn", "Установить", True)

        elif state == "queued":
            self.status_label.setText(message or "В очереди…")
            self.status_label.setStyleSheet(
                f"color: {STATUS_WARNING}; font-size: 12px;"
            )
            self._set_button_style("GhostBtn", "В очереди", False)

        elif state == "installing":
            self.status_label.setText(message or "Установка…")
            self.status_label.setStyleSheet(f"color: {STATUS_INFO}; font-size: 12px;")
            self._set_button_style("GhostBtn", "Установка…", False)

        elif state == "installed":
            text = message or "Установлено"
            color = STATUS_WARNING if "Уже" in text else STATUS_SUCCESS
            self.status_label.setText(text)
            self.status_label.setStyleSheet(f"color: {color}; font-size: 12px;")
            self._set_button_style("SecondaryBtn", "Переустановить", True)

        elif state == "error":
            text = message or "Ошибка"
            self.status_label.setText(text)
            self.status_label.setStyleSheet(f"color: {STATUS_ERROR}; font-size: 12px;")
            self._set_button_style("AccentSoftBtn", "Повторить", True)

        else:
            # cancelled и прочее
            self.status_label.setText(message or "Отменено")
            self.status_label.setStyleSheet(f"color: {STATUS_ERROR}; font-size: 12px;")
            self._set_button_style("AccentSoftBtn", "Установить", True)

    def _on_click(self) -> None:
        if self._state in ("queued", "installing"):
            return
        payload = dict(self.app_data)
        if self._state == "installed":
            payload["force"] = True
        self.install_requested.emit(payload)
