"""ActivityRings — кольцевая диаграмма результатов теста (QPainter)."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QColor, QPen, QFont
from PyQt6.QtCore import QRectF, Qt

from frontend.theme import (
    BORDER_SUBTLE,
    STATUS_SUCCESS,
    STATUS_WARNING,
    STATUS_ERROR,
    TEXT_SECONDARY,
    TEXT_PRIMARY,
)


class ActivityRings(QWidget):
    def __init__(
        self,
        parent: Optional[QWidget] = None,
        width: int = 240,
        height: int = 240,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("ActivityRings")
        self.setFixedSize(width, height)
        self.setStyleSheet("background: transparent;")
        self.setAutoFillBackground(False)

        self.center_x = width / 2
        self.center_y = height / 2
        self.ring_thickness = 14
        self.gap = 4

        self.r1 = min(width, height) / 2 - 14
        self.r2 = self.r1 - self.ring_thickness - self.gap
        self.r3 = self.r2 - self.ring_thickness - self.gap

        self._ok = 0
        self._warn = 0
        self._err = 0
        self._label = "Проверка"

    def draw(
        self,
        ok_count: int,
        warn_count: int,
        error_count: int,
        label: str = "Проверка",
    ) -> None:
        self._ok = int(ok_count)
        self._warn = int(warn_count)
        self._err = int(error_count)
        self._label = label
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Фоновые треки
        for r in (self.r1, self.r2, self.r3):
            self._draw_ring(painter, r, 360, QColor(BORDER_SUBTLE))

        total_real = self._ok + self._warn + self._err
        total = max(total_real, 1)

        if self._ok > 0:
            self._draw_ring(
                painter, self.r3, -360 * self._ok / total, QColor(STATUS_SUCCESS)
            )
        if self._warn > 0:
            self._draw_ring(
                painter, self.r2, -360 * self._warn / total, QColor(STATUS_WARNING)
            )
        if self._err > 0:
            self._draw_ring(
                painter, self.r1, -360 * self._err / total, QColor(STATUS_ERROR)
            )

        painter.setPen(QColor(TEXT_SECONDARY))
        painter.setFont(QFont("Segoe UI", 11))
        painter.drawText(
            QRectF(self.center_x - 70, self.center_y - 20, 140, 22),
            Qt.AlignmentFlag.AlignCenter,
            self._label,
        )
        painter.setPen(QColor(TEXT_PRIMARY))
        font = QFont("Segoe UI", 15)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.drawText(
            QRectF(self.center_x - 70, self.center_y + 4, 140, 28),
            Qt.AlignmentFlag.AlignCenter,
            f"{total_real} шт.",
        )
        painter.end()

    def _draw_ring(
        self, painter: QPainter, radius: float, extent: float, color: QColor
    ) -> None:
        rect = QRectF(
            self.center_x - radius,
            self.center_y - radius,
            radius * 2,
            radius * 2,
        )
        pen = QPen(color)
        pen.setWidth(self.ring_thickness)
        pen.setCapStyle(Qt.PenCapStyle.FlatCap)
        painter.setPen(pen)
        painter.drawArc(rect, 90 * 16, int(extent * 16))
