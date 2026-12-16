"""Точка входа Instally (PyQt6, v0.9.0)."""

from __future__ import annotations

import os
import subprocess
import sys

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon

from version import __version__
from frontend.theme import APP_STYLESHEET
from frontend.icons import make_app_icon
from frontend.qt_adapter import UiAdapter
from frontend.main_window import MainWindow
from data.catalog_loader import parse_catalog_for_ui
from utils.os_handling import get_admin_permisions
from utils.logging import logger

CHOCO_CACHE_DIR = r"C:\ChocolateyCache"


def _configure_choco_cache() -> None:
    if sys.platform != "win32":
        return
    CREATE_NO_WINDOW = 0x08000000
    try:
        os.makedirs(CHOCO_CACHE_DIR, exist_ok=True)
    except OSError:
        pass

    choco_path = r"C:\ProgramData\chocolatey\bin\choco.exe"
    if not os.path.exists(choco_path):
        choco_path = "choco"
    try:
        subprocess.run(
            [choco_path, "config", "set", "cacheLocation", CHOCO_CACHE_DIR],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
            shell=False,
            timeout=15,
        )
    except Exception:
        pass


def _set_app_icon(window: MainWindow) -> None:
    if getattr(sys, "frozen", False):
        icon_path = os.path.join(sys._MEIPASS, "icon.ico")
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base, "icon.ico")

    if os.path.exists(icon_path):
        window.setWindowIcon(QIcon(icon_path))
    else:
        window.setWindowIcon(make_app_icon("Instally", size=64))


def _set_windows_app_id() -> None:
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "mycompany.instally.app.1"
        )


def main() -> None:
    get_admin_permisions()
    _configure_choco_cache()
    _set_windows_app_id()

    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLESHEET)
    app.setApplicationName("Instally")
    app.setApplicationVersion(__version__)

    catalog_data = parse_catalog_for_ui()
    adapter = UiAdapter()
    window = MainWindow(catalog_data, adapter=adapter)
    _set_app_icon(window)
    window.show()

    logger.info("Instally {} запущен (PyQt6 UI)", __version__)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
