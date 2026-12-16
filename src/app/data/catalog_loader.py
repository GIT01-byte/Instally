"""Загрузка и группировка CATALOG под текущую ОС для UI."""

from __future__ import annotations

import platform
from typing import Any, Dict, List


def parse_catalog_for_ui() -> Dict[str, List[Dict[str, Any]]]:
    """Преобразует CATALOG в {category: [app_dict, ...]} с учётом ОС.

    Импорт CATALOG выполняется внутри функции, чтобы кнопка
    «Обновить каталог» могла перечитать модули через importlib.reload().
    """
    from data.catalog import CATALOG

    system = platform.system().lower()
    if system == "windows":
        pkg_key, winget_key, snap_key = "choco", "winget", None
    elif system == "linux":
        pkg_key, winget_key, snap_key = "apt", None, "snap"
    else:
        pkg_key, winget_key, snap_key = "choco", "winget", None

    groups: Dict[str, List[Dict[str, Any]]] = {}
    for item in CATALOG:
        cat = item.get("category", "Прочее")
        pkg = str(item.get(pkg_key, "") or "").strip()
        download_url = str(item.get("download_url", "") or "").strip()

        # Программа доступна, если есть пакет для текущего менеджера или прямая ссылка
        if not pkg and not download_url:
            continue

        groups.setdefault(cat, []).append(
            {
                "name": str(item.get("name", "")),
                "desc": str(item.get("desc", "")),
                "package": pkg,
                "winget": (
                    str(item.get(winget_key, "") or "").strip() if winget_key else ""
                ),
                "snap": str(item.get(snap_key, "") or "").strip() if snap_key else "",
                "snap_classic": bool(item.get("snap_classic", False)),
                "download_url": download_url,
                "category": str(cat),
            }
        )
    return groups
