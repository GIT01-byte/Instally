"""Загрузка и группировка CATALOG под текущую ОС для UI."""

from __future__ import annotations

import platform
from typing import Any, Dict, List


def _is_available_for_os(item: Dict[str, Any], system: str) -> bool:
    """Проверить наличие пакета или прямой ссылки для указанной ОС."""
    os_name = system.lower()
    download_url = str(item.get("download_url", "") or "").strip()
    if download_url:
        return True
    if os_name == "windows":
        keys = ("choco", "winget")
    elif os_name == "linux":
        keys = ("apt", "dnf", "snap")
    else:
        keys = ("choco", "winget")
    return any(str(item.get(key, "") or "").strip() for key in keys)


def parse_catalog_for_ui() -> Dict[str, List[Dict[str, Any]]]:
    """Преобразовать CATALOG в группы приложений для текущей ОС."""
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
        if not _is_available_for_os(item, system):
            continue
        cat = item.get("category", "Прочее")
        pkg = str(item.get(pkg_key, "") or "").strip()
        download_url = str(item.get("download_url", "") or "").strip()
        groups.setdefault(cat, []).append(
            {
                "name": str(item.get("name", "")),
                "desc": str(item.get("desc", "")),
                "package": pkg,
                "winget": str(item.get(winget_key, "") or "").strip() if winget_key else "",
                "snap": str(item.get(snap_key, "") or "").strip() if snap_key else "",
                "snap_classic": bool(item.get("snap_classic", False)),
                "download_url": download_url,
                "category": str(cat),
            }
        )
    return groups
