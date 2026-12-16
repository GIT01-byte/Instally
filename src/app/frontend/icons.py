"""Программные иконки (без внешних ресурсов) + fallback-иконки программ."""

from __future__ import annotations

import math
import re

from PyQt6.QtCore import Qt, QRectF, QPointF, QSize
from PyQt6.QtGui import (
    QIcon,
    QPixmap,
    QPainter,
    QColor,
    QPen,
    QFont,
    QPainterPath,
    QBrush,
)

from frontend.theme import (
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    ACCENT_PRIMARY,
    STATUS_INFO,
    STATUS_SUCCESS,
    STATUS_WARNING,
    STATUS_ERROR,
    BG_SURFACE_HOVER,
)


def _canvas(size: int):
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    return pm, p


def make_search_icon(size: int = 16, color: str = TEXT_SECONDARY) -> QIcon:
    pm, p = _canvas(size)
    pen = QPen(QColor(color), max(1.4, size * 0.09))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    cx, cy = size * 0.42, size * 0.42
    r = size * 0.26
    p.drawEllipse(QPointF(cx, cy), r, r)
    p.drawLine(QPointF(cx + r * 0.72, cy + r * 0.72), QPointF(size * 0.88, size * 0.88))
    p.end()
    return QIcon(pm)


def make_gear_icon(size: int = 18, color: str = TEXT_PRIMARY) -> QIcon:
    pm, p = _canvas(size)
    pen = QPen(QColor(color), max(1.5, size * 0.10))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    cx = cy = size / 2
    r_out = size * 0.28
    r_in = size * 0.14
    p.drawEllipse(QPointF(cx, cy), r_out, r_out)
    p.drawEllipse(QPointF(cx, cy), r_in, r_in)
    for i in range(8):
        ang = i * math.pi / 4
        x1 = cx + math.cos(ang) * r_out
        y1 = cy + math.sin(ang) * r_out
        x2 = cx + math.cos(ang) * (r_out + size * 0.12)
        y2 = cy + math.sin(ang) * (r_out + size * 0.12)
        p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
    p.end()
    return QIcon(pm)


def make_refresh_icon(size: int = 18, color: str = TEXT_PRIMARY) -> QIcon:
    pm, p = _canvas(size)
    pen = QPen(QColor(color), max(1.5, size * 0.10))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    rect = QRectF(size * 0.18, size * 0.18, size * 0.64, size * 0.64)
    p.drawArc(rect, 40 * 16, 280 * 16)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(QColor(color)))
    path = QPainterPath()
    ax, ay = size * 0.78, size * 0.30
    path.moveTo(ax, ay)
    path.lineTo(ax - size * 0.20, ay - size * 0.02)
    path.lineTo(ax - size * 0.06, ay + size * 0.18)
    path.closeSubpath()
    p.drawPath(path)
    p.end()
    return QIcon(pm)


def make_close_icon(size: int = 14, color: str = TEXT_SECONDARY) -> QIcon:
    pm, p = _canvas(size)
    pen = QPen(QColor(color), max(1.5, size * 0.12))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    m = size * 0.22
    p.drawLine(QPointF(m, m), QPointF(size - m, size - m))
    p.drawLine(QPointF(size - m, m), QPointF(m, size - m))
    p.end()
    return QIcon(pm)


def make_log_icon(size: int = 16, color: str = TEXT_SECONDARY) -> QIcon:
    pm, p = _canvas(size)
    pen = QPen(QColor(color), max(1.3, size * 0.09))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    rect = QRectF(size * 0.15, size * 0.18, size * 0.70, size * 0.64)
    p.drawRoundedRect(rect, 2, 2)
    p.drawLine(QPointF(size * 0.28, size * 0.40), QPointF(size * 0.44, size * 0.50))
    p.drawLine(QPointF(size * 0.28, size * 0.60), QPointF(size * 0.44, size * 0.50))
    p.drawLine(QPointF(size * 0.50, size * 0.62), QPointF(size * 0.72, size * 0.62))
    p.end()
    return QIcon(pm)


def _initials(name: str) -> str:
    name = (name or "").strip()
    if not name:
        return "?"
    words = [w for w in re.split(r"[\s\-_/]+", name) if w]
    if len(words) >= 2:
        return (words[0][0] + words[1][0]).upper()
    return words[0][:2].upper()


def make_app_icon(name: str, category: str = "", size: int = 28) -> QIcon:
    """Fallback-иконка программы: скруглённый квадрат + 1–2 буквы."""
    pm, p = _canvas(size)
    palette = [
        ACCENT_PRIMARY,
        STATUS_INFO,
        STATUS_SUCCESS,
        STATUS_WARNING,
        STATUS_ERROR,
        "#EC4899",
        "#06B6D4",
    ]
    idx = sum(ord(c) for c in (name or "?")) % len(palette)
    accent = QColor(palette[idx])

    rect = QRectF(1, 1, size - 2, size - 2)
    bg = QColor(BG_SURFACE_HOVER)
    border = QColor(accent.red(), accent.green(), accent.blue(), 140)
    p.setPen(QPen(border, 1.2))
    p.setBrush(QBrush(bg))
    p.drawRoundedRect(rect, size * 0.26, size * 0.26)

    font = QFont("Segoe UI", max(9, int(size * 0.34)))
    font.setWeight(QFont.Weight.Bold)
    p.setFont(font)
    p.setPen(accent)
    p.drawText(rect, Qt.AlignmentFlag.AlignCenter, _initials(name))
    p.end()
    return QIcon(pm)
