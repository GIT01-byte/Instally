"""QLabel с обрезкой текста по ширине (elide) и тултипом полного текста."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import QLabel, QSizePolicy, QWidget
from PyQt6.QtCore import Qt


class ElidedLabel(QLabel):
    def __init__(
        self,
        text: str = "",
        parent: Optional[QWidget] = None,
        mode: Qt.TextElideMode = Qt.TextElideMode.ElideRight,
    ) -> None:
        super().__init__(parent)
        self._full_text = text or ""
        self._mode = mode
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(0)
        self.setTextFormat(Qt.TextFormat.PlainText)
        super().setText(self._full_text)
        self.setToolTip(self._full_text)

    def setFullText(self, text: str) -> None:
        self._full_text = text or ""
        self.setToolTip(self._full_text)
        self._apply_elide()

    def fullText(self) -> str:
        return self._full_text

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_elide()

    def _apply_elide(self) -> None:
        fm = self.fontMetrics()
        w = max(10, self.width())
        elided = fm.elidedText(self._full_text, self._mode, w)
        super().setText(elided)
