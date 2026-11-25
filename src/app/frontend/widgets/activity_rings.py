"""ActivityRings — визуализация трёх колец (OK/Warning/Error) на PyQt6."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QColor, QPen, QFont
from PyQt6.QtCore import QRectF, Qt

from frontend.styles import (
    BG_PANEL,
    SUCCESS,
    WARNING,
    DANGER,
    FG_MUTED,
    FG_TITLE,
)


class ActivityRings(QWidget):
    """Три кольца: зелёное (OK), жёлтое (warning), красное (error)."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        width: int = 300,
        height: int = 300,
        bg: str = BG_PANEL,
    ) -> None:
        super().__init__(parent)
        self.setFixedSize(width, height)

        self.center_x = width / 2
        self.center_y = height / 2
        self.ring_thickness = 18
        self.gap = 4

        self.r1 = min(width, height) / 2 - 15
        self.r2 = self.r1 - self.ring_thickness - self.gap
        self.r3 = self.r2 - self.ring_thickness - self.gap

        self._ok = 0
        self._warn = 0
        self._err = 0
        self._bg = bg

    def draw(self, ok_count: int, warn_count: int, error_count: int) -> None:
        """Обновить показатели и перерисовать кольца."""
        self._ok = int(ok_count)
        self._warn = int(warn_count)
        self._err = int(error_count)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Фон
        painter.fillRect(self.rect(), QColor(self._bg))

        # Фоновые кольца
        for r in (self.r1, self.r2, self.r3):
            self._draw_ring(painter, r, 360, QColor("#333544"))

        total = max(self._ok + self._warn + self._err, 1)

        # Активные кольца (внутри → наружу)
        if self._ok > 0:
            self._draw_ring(painter, self.r3, -360 * self._ok / total, QColor(SUCCESS))
        if self._warn > 0:
            self._draw_ring(
                painter, self.r2, -360 * self._warn / total, QColor(WARNING)
            )
        if self._err > 0:
            self._draw_ring(painter, self.r1, -360 * self._err / total, QColor(DANGER))

        # Текст по центру
        painter.setPen(QColor(FG_MUTED))
        painter.setFont(QFont("Segoe UI", 12))
        painter.drawText(
            QRectF(self.center_x - 60, self.center_y - 20, 120, 24),
            Qt.AlignmentFlag.AlignCenter,
            "Тест",
        )
        painter.setPen(QColor(FG_TITLE))
        font = QFont("Segoe UI", 16)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.drawText(
            QRectF(self.center_x - 60, self.center_y + 4, 120, 30),
            Qt.AlignmentFlag.AlignCenter,
            f"{total} шт.",
        )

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
