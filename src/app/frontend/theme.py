"""Дизайн-токены и глобальный QSS для Instally (PyQt6)."""

from __future__ import annotations

# === Цветовые токены ===
BG_CANVAS = "#14151B"
BG_SURFACE = "#1E2029"
BG_SURFACE_HOVER = "#262936"
BG_INPUT = "#181A22"

BORDER_SUBTLE = "#2E3140"
BORDER_FOCUS = "#8B5CF6"

TEXT_PRIMARY = "#F3F4F8"
TEXT_SECONDARY = "#9CA3B5"
TEXT_MUTED = "#6B7280"

ACCENT_PRIMARY = "#8B5CF6"
ACCENT_HOVER = "#7C3AED"
ACCENT_PRESSED = "#6D28D9"
ACCENT_SOFT = "rgba(139, 92, 246, 0.16)"

STATUS_SUCCESS = "#10B981"
STATUS_WARNING = "#F59E0B"
STATUS_ERROR = "#EF4444"
STATUS_INFO = "#3B82F6"

# === Радиусы / отступы ===
RADIUS_CARD = 10
RADIUS_BUTTON = 8
RADIUS_BADGE = 6
RADIUS_MODAL = 12

MAX_CATALOG_COLUMNS = 4

# Совместимость со старыми импортами (если где-то остались)
BG_ROOT = BG_CANVAS
BG_PANEL = BG_SURFACE
BG_CARD = BG_SURFACE
BG_CARD_HOVER = BG_SURFACE_HOVER
BORDER = BORDER_SUBTLE
ACCENT = ACCENT_PRIMARY
ACCENT_HOVER_OLD = ACCENT_HOVER
ACCENT_DARK = ACCENT_PRESSED
SUCCESS = STATUS_SUCCESS
WARNING = STATUS_WARNING
DANGER = STATUS_ERROR
DANGER_HOVER = "#F87171"
FG_TITLE = TEXT_PRIMARY
FG_TEXT = TEXT_PRIMARY
FG_MUTED = TEXT_SECONDARY
FG_DIM = TEXT_MUTED

APP_STYLESHEET = f"""
QWidget {{
    font-family: "Inter", "Segoe UI", sans-serif;
    font-size: 13px;
    color: {TEXT_PRIMARY};
}}

QMainWindow, QDialog#LogDialog {{
    background-color: {BG_CANVAS};
}}
QDialog#ServiceMenuDialog {{
    background-color: transparent;
}}

QWidget#CentralWidget, QWidget#TopBar, QWidget#CatalogContainer,
QWidget#CatalogSection, QWidget#CatalogGrid, QWidget#BottomPanel,
QWidget#ModalContent, QWidget#CheckRow, QWidget#TaskItemWidget,
QWidget#ActivityRings, QWidget#DiagRow {{
    background-color: transparent;
}}

QLabel {{
    background-color: transparent;
    color: {TEXT_PRIMARY};
}}
QLabel#AppTitle {{
    font-size: 19px;
    font-weight: 600;
    color: {TEXT_PRIMARY};
}}
QLabel#SectionTitle {{
    font-size: 15px;
    font-weight: 600;
    color: {ACCENT_PRIMARY};
}}
QLabel#ModalTitle, QLabel#WindowTitle {{
    font-size: 16px;
    font-weight: 600;
    color: {TEXT_PRIMARY};
}}
QLabel#SectionCount, QLabel#MutedLabel, QLabel#StatusLabel, QLabel#TaskPath {{
    color: {TEXT_SECONDARY};
    font-size: 12px;
}}
QLabel#CardTitle {{
    font-size: 14px;
    font-weight: 600;
    color: {TEXT_PRIMARY};
}}
QLabel#CardDesc {{
    font-size: 12px;
    color: {TEXT_SECONDARY};
}}
QLabel#CardStatus {{
    font-size: 12px;
    font-weight: 500;
}}
QLabel#QueueTitle {{
    font-size: 11px;
    font-weight: 600;
    color: {TEXT_MUTED};
}}
QLabel#CheckTitle {{
    font-size: 13px;
    color: {TEXT_PRIMARY};
}}
QLabel#CheckDetail {{
    font-size: 12px;
    color: {TEXT_SECONDARY};
}}

QScrollArea, QScrollArea#CatalogScroll {{
    background: transparent;
    border: none;
}}
QScrollArea > QWidget > QWidget {{
    background: transparent;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #3A3F52;
    min-height: 24px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical:hover {{
    background: #525875;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
    background: transparent;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}
QScrollBar:horizontal {{
    height: 0px;
}}

QFrame#AppCard {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 10px;
}}
QFrame#AppCard:hover {{
    background-color: {BG_SURFACE_HOVER};
    border-color: #3A3F52;
}}

QPushButton {{
    background-color: {BG_SURFACE};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 8px;
    padding: 6px 12px;
    font-weight: 500;
    font-size: 13px;
}}
QPushButton:hover {{
    background-color: {BG_SURFACE_HOVER};
    border-color: #3A3F52;
}}
QPushButton:pressed {{
    background-color: {BG_INPUT};
}}
QPushButton:focus {{
    border-color: {BORDER_FOCUS};
}}
QPushButton:disabled {{
    color: {TEXT_MUTED};
    background-color: {BG_SURFACE};
    border-color: {BORDER_SUBTLE};
}}

QPushButton#PrimaryBtn {{
    background-color: {ACCENT_PRIMARY};
    color: #FFFFFF;
    border: 1px solid {ACCENT_PRIMARY};
    padding: 9px 16px;
    font-weight: 600;
}}
QPushButton#PrimaryBtn:hover {{
    background-color: {ACCENT_HOVER};
    border-color: {ACCENT_HOVER};
}}
QPushButton#PrimaryBtn:pressed {{
    background-color: {ACCENT_PRESSED};
    border-color: {ACCENT_PRESSED};
}}

QPushButton#AccentSoftBtn {{
    background-color: rgba(139, 92, 246, 0.16);
    color: {ACCENT_PRIMARY};
    border: 1px solid rgba(139, 92, 246, 0.30);
    font-weight: 600;
}}
QPushButton#AccentSoftBtn:hover {{
    background-color: {ACCENT_PRIMARY};
    color: #FFFFFF;
    border-color: {ACCENT_PRIMARY};
}}
QPushButton#AccentSoftBtn:pressed {{
    background-color: {ACCENT_PRESSED};
    border-color: {ACCENT_PRESSED};
}}
QPushButton#AccentSoftBtn:disabled {{
    background-color: rgba(139, 92, 246, 0.08);
    color: {TEXT_MUTED};
    border-color: {BORDER_SUBTLE};
}}

QPushButton#SecondaryBtn {{
    background-color: #262936;
    color: {TEXT_PRIMARY};
    border: 1px solid #3A3F52;
}}
QPushButton#SecondaryBtn:hover {{
    background-color: #2E3140;
    border-color: {ACCENT_PRIMARY};
}}

QPushButton#GhostBtn {{
    background-color: transparent;
    color: {TEXT_SECONDARY};
    border: 1px solid transparent;
    padding: 5px 10px;
}}
QPushButton#GhostBtn:hover {{
    background-color: {BG_SURFACE_HOVER};
    color: {TEXT_PRIMARY};
}}

QPushButton#IconBtn {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 8px;
    padding: 0px;
    min-width: 34px;
    max-width: 34px;
    min-height: 34px;
    max-height: 34px;
}}
QPushButton#IconBtn:hover {{
    background-color: {BG_SURFACE_HOVER};
    border-color: {ACCENT_PRIMARY};
}}

QPushButton#CancelTaskBtn {{
    background-color: transparent;
    border: none;
    color: {STATUS_ERROR};
    padding: 4px 6px;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton#CancelTaskBtn:hover {{
    background-color: rgba(239, 68, 68, 0.12);
}}
QPushButton#CancelTaskBtn:pressed {{
    background-color: rgba(239, 68, 68, 0.20);
}}

QLineEdit {{
    background-color: {BG_INPUT};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 8px;
    padding: 8px 12px;
    selection-background-color: {ACCENT_PRIMARY};
}}
QLineEdit:focus {{
    border-color: {BORDER_FOCUS};
}}
QLineEdit QToolButton {{
    background: transparent;
    border: none;
    padding: 0px;
}}

QCheckBox {{
    background: transparent;
    color: {TEXT_SECONDARY};
    spacing: 8px;
    font-size: 13px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid #3A3F52;
    background-color: {BG_INPUT};
}}
QCheckBox::indicator:hover {{
    border-color: {ACCENT_PRIMARY};
}}
QCheckBox::indicator:checked {{
    background-color: {ACCENT_PRIMARY};
    border-color: {ACCENT_PRIMARY};
}}

QProgressBar {{
    background-color: {BG_INPUT};
    border: none;
    border-radius: 3px;
    height: 6px;
    text-align: center;
}}
QProgressBar::chunk {{
    background-color: {ACCENT_PRIMARY};
    border-radius: 3px;
}}
QProgressBar#GlobalProgress {{
    background-color: #181A22;
    border-radius: 3px;
    margin: 0px;
}}

QListWidget {{
    background: transparent;
    border: none;
    outline: none;
}}
QListWidget::item {{
    background: transparent;
    border: none;
    padding: 0px;
    margin: 0px;
}}
QListWidget::item:hover {{
    background: transparent;
}}

QFrame#TaskQueuePanel {{
    background-color: {BG_SURFACE};
    border-top: 1px solid {BORDER_SUBTLE};
}}
QFrame#FooterBar {{
    background-color: {BG_SURFACE};
    border-top: 1px solid {BORDER_SUBTLE};
}}

QFrame#ServiceModal {{
    background-color: {BG_SURFACE};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 12px;
}}
QWidget#ModalHeader {{
    background-color: {BG_SURFACE};
    border-top-left-radius: 12px;
    border-top-right-radius: 12px;
    border-bottom: 1px solid {BORDER_SUBTLE};
}}
QFrame#DiagCard {{
    background-color: {BG_CANVAS};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 10px;
}}

QPlainTextEdit#LogView {{
    background-color: #101117;
    color: #D7D7E0;
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 8px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 12px;
    padding: 10px;
}}

QToolTip {{
    background-color: #262936;
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_SUBTLE};
    padding: 6px 8px;
}}
"""
