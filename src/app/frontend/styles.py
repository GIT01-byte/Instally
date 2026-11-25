BG_ROOT = "#282a36"  # Основной фон
BG_PANEL = "#1e1f29"  # Панель задач
BG_CARD = "#343746"  # Карточки
BG_CARD_HOVER = "#42455a"  # Ховер карточки
BG_INPUT = "#1e1f29"  # Ввод/поля

FG_TITLE = "#f8f8f2"
FG_TEXT = "#d7d7e0"
FG_MUTED = "#8b8d9a"
FG_DIM = "#5f6170"

ACCENT = "#bd93f9"
ACCENT_HOVER = "#caa9fa"
ACCENT_DARK = "#8a5cf6"

CANCEL_BTN_WIDTH = 90
CANCEL_BTN_HEIGHT = 28
TASK_ITEM_HEIGHT = 32

SUCCESS = "#50fa7b"
WARNING = "#f1fa8c"
DANGER = "#ff5555"
DANGER_HOVER = "#ff6e6e"
BORDER = "#44475a"

# Размеры
CARD_WIDTH = 280
CARD_HEIGHT = 160
TASK_QUEUE_HEIGHT = 80
MAX_CATALOG_COLUMNS = 4
CANCEL_BTN_WIDTH = 90
CANCEL_BTN_HEIGHT = 28
TASK_ITEM_HEIGHT = 32

APP_STYLESHEET = """
QWidget {{
background-color: {BG_ROOT};
color: {FG_TEXT};
font-family: "Segoe UI", Roboto, Arial, sans-serif;
}}

QFrame {{
background-color: {BG_ROOT};
}}

QLabel {{
color: {FG_TEXT};
}}

QLineEdit {{
background-color: {BG_INPUT};
color: {FG_MUTED};
border: 1px solid {BORDER};
padding: 4px;
border-radius: 4px;
}}

QPushButton {{
background-color: {ACCENT_DARK};
color: white;
border: none;
padding: 8px 12px;
border-radius: 4px;
font-weight: 600;
}}
QPushButton:hover {{
background-color: {ACCENT};
}}
QPushButton:pressed {{
background-color: {ACCENT_HOVER};
}}

QProgressBar {{
border: 1px solid {BORDER};
text-align: center;
height: 6px;
background: {BG_PANEL};
}}
QProgressBar::chunk {{
background: {ACCENT};
}}

QScrollBar:vertical {{
width: 8px;
background: {BG_ROOT};
}}
QScrollBar::handle:vertical {{
background: {ACCENT};
min-height: 20px;
border-radius: 4px;
}}
""".format(
    BG_ROOT=BG_ROOT,
    FG_TEXT=FG_TEXT,
    FG_MUTED=FG_MUTED,
    BG_INPUT=BG_INPUT,
    BORDER=BORDER,
    ACCENT=ACCENT,
    ACCENT_HOVER=ACCENT_HOVER,
    ACCENT_DARK=ACCENT_DARK,
    BG_PANEL=BG_PANEL,
)
