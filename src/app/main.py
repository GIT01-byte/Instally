"""Точка входа Instally на PyQt6."""

from __future__ import annotations

import sys
import subprocess
import os
import platform

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon

from frontend.styles import APP_STYLESHEET
from frontend.qt_adapter import UiAdapter
from frontend.main_window import MainWindow
from data.catalog import CATALOG
from utils.os_handling import get_admin_permisions
from utils.logging import logger

CHOCO_CACHE_DIR = r"C:\ChocolateyCache"


def _configure_choco_cache() -> None:
    """Настроить кэш Chocolatey в отдельной папке (Windows)."""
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
    cmd = [choco_path, "config", "set", "cacheLocation", CHOCO_CACHE_DIR]
    try:
        subprocess.run(
            cmd,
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
    """Установить иконку окна (работает и в .exe, и в исходниках)."""
    if getattr(sys, "frozen", False):
        icon_path = os.path.join(sys._MEIPASS, "icon.ico")
    else:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base_path, "icon.ico")

    if os.path.exists(icon_path):
        window.setWindowIcon(QIcon(icon_path))
    else:
        logger.warning("Иконка не найдена: %s", icon_path)


def _set_windows_app_id() -> None:
    """Задать AppUserModelID для корректной группировки в панели задач Windows."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "mycompany.instally.app.1"
        )


def _parse_catalog_for_ui() -> dict[str, list[tuple]]:
    """Сгруппировать CATALOG по категориям с учётом ОС."""
    system = platform.system().lower()
    if system == "windows":
        pkg_key, winget_key, snap_key = "choco", "winget", None
    elif system == "linux":
        pkg_key, winget_key, snap_key = "apt", None, "snap"
    else:
        pkg_key, winget_key, snap_key = "choco", "winget", None

    groups: dict[str, list[tuple]] = {}
    for item in CATALOG:
        cat = item.get("category")
        pkg = item.get(pkg_key, "").strip()
        download_url = item.get("download_url", "").strip()
        if not pkg and not download_url:
            continue

        winget_pkg = item.get(winget_key, "").strip() if winget_key else ""
        snap_pkg = item.get(snap_key, "").strip() if snap_key else ""
        is_snap_classic = item.get("snap_classic", False)

        groups.setdefault(cat, []).append(
            (
                item["name"],
                item["desc"],
                pkg,
                winget_pkg,
                snap_pkg,
                is_snap_classic,
                download_url,
            )
        )
    return groups


def main() -> None:
    get_admin_permisions()
    _configure_choco_cache()
    _set_windows_app_id()

    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLESHEET)

    catalog_data = _parse_catalog_for_ui()
    adapter = UiAdapter()
    window = MainWindow(catalog_data, adapter=adapter)
    _set_app_icon(window)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
