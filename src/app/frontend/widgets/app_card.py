"""
AppCard — карточка приложения (QFrame) с сигналами.
Принимает payload в виде кортежа:
    (name, desc, pkg, winget_pkg, snap_pkg, is_snap_classic, download_url)
и преобразует его в dict для дальнейшей работы.
"""

from __future__ import annotations

from typing import Dict, Optional, Tuple, Union

from PyQt6.QtWidgets import (
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QSizePolicy,
    QWidget,
)
from PyQt6.QtCore import pyqtSignal, Qt


class AppCard(QFrame):
    """
    Карточка приложения для PyQt6.

    payload может быть:
      - кортежем: (name, desc, pkg, winget_pkg, snap_pkg, is_snap_classic, download_url)
      - словарём с ключами: name, desc, package/pkg, winget, snap,
        snap_classic, download_url

    Сигнал install_requested испускает dict с нормализованными ключами:
        name, desc, package, winget, snap, snap_classic, download_url
    """

    install_requested = pyqtSignal(dict)

    def __init__(
        self,
        payload: Union[Tuple, Dict[str, object]],
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)

        self.payload = self._normalize_payload(payload)

        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(
            "border: 1px solid #44475a; border-radius: 6px; padding: 8px;"
        )

        layout = QVBoxLayout(self)
        layout.setSpacing(6)

        # Заголовок
        title_text = str(self.payload.get("name", "Программа"))
        self.title_lbl = QLabel(title_text)
        self.title_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
        self.title_lbl.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.title_lbl)

        # Описание
        desc_text = str(self.payload.get("desc", ""))
        self.desc_lbl = QLabel(desc_text)
        self.desc_lbl.setWordWrap(True)
        self.desc_lbl.setStyleSheet("color: #d7d7e0; font-size: 11px;")
        self.desc_lbl.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.desc_lbl)

        # Кнопка
        btn_text = "Скачать ZIP" if self.payload.get("download_url") else "Установить"
        self.install_btn = QPushButton(btn_text)
        self.install_btn.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.install_btn.setStyleSheet("padding: 6px 12px; font-weight: 600;")
        self.install_btn.clicked.connect(self._on_click)
        layout.addWidget(self.install_btn)

    @staticmethod
    def _normalize_payload(
        payload: Union[Tuple, Dict[str, object]],
    ) -> Dict[str, object]:
        """Привести кортеж или словарь к единому dict."""
        if isinstance(payload, dict):
            # Уже словарь — просто приводим ключи к единому виду
            return {
                "name": payload.get("name", ""),
                "desc": payload.get("desc", ""),
                "package": payload.get("package") or payload.get("pkg", ""),
                "winget": payload.get("winget") or payload.get("winget_pkg", ""),
                "snap": payload.get("snap") or payload.get("snap_pkg", ""),
                "snap_classic": payload.get(
                    "snap_classic", payload.get("is_snap_classic", False)
                ),
                "download_url": payload.get("download_url", ""),
            }

        # Ожидаем кортеж из 7 элементов
        if isinstance(payload, tuple):
            if len(payload) >= 7:
                name, desc, pkg, winget_pkg, snap_pkg, is_snap_classic, download_url = (
                    payload[:7]
                )
            else:
                # На случай неполного кортежа — заполняем пустыми значениями
                padded = list(payload) + [""] * (7 - len(payload))
                name, desc, pkg, winget_pkg, snap_pkg, is_snap_classic, download_url = (
                    padded[:7]
                )
            return {
                "name": name or "",
                "desc": desc or "",
                "package": pkg or "",
                "winget": winget_pkg or "",
                "snap": snap_pkg or "",
                "snap_classic": bool(is_snap_classic),
                "download_url": download_url or "",
            }

        # Неизвестный тип — возвращаем пустой dict
        return {
            "name": "",
            "desc": "",
            "package": "",
            "winget": "",
            "snap": "",
            "snap_classic": False,
            "download_url": "",
        }

    def _on_click(self) -> None:
        """Испустить сигнал с нормализованным dict."""
        self.install_requested.emit(self.payload)
