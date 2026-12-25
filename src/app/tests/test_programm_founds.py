"""Тест наличия пакетов в репозиториях (Choco/Winget для Windows, Apt/Snap/Dnf для Linux)."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple, Union

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from data.catalog import CATALOG

_CACHE_TTL_SECONDS = 300
_CHECK_CACHE: dict[tuple[Callable[[str], bool], str], tuple[float, bool]] = {}

def clear_check_cache() -> None:
    """Очистить кэш результатов поиска пакетов (удобно для тестов)."""
    _CHECK_CACHE.clear()

def _cached_check(checker: Callable[[str], bool], package: str) -> bool:
    key = (checker, package)
    cached = _CHECK_CACHE.get(key)
    now = time.monotonic()
    if cached and now - cached[0] < _CACHE_TTL_SECONDS:
        return cached[1]
    result = checker(package)
    _CHECK_CACHE[key] = (now, result)
    return result


def get_os() -> str:
    if sys.platform == "win32":
        return "windows"
    if sys.platform.startswith("linux"):
        return "linux"
    return "unknown"


def _find_exe(name: str, extra_paths: list[str] | None = None) -> str | None:
    path = shutil.which(name)
    if path:
        return path
    if extra_paths:
        for p in extra_paths:
            if os.path.exists(p):
                return p
    return None


def _check_choco(pkg: str) -> bool:
    choco = _find_exe("choco", [r"C:\ProgramData\chocolatey\bin\choco.exe"])
    if not choco:
        return False
    try:
        result = subprocess.run(
            [choco, "search", "--exact", "--limit-output", pkg],
            capture_output=True,
            text=True,
            timeout=12,
            creationflags=0x08000000 if sys.platform == "win32" else 0,
        )
        return bool(result.stdout.strip())
    except Exception:
        return False


def _check_winget(pkg: str) -> bool:
    winget = _find_exe(
        "winget",
        [
            os.path.join(
                os.environ.get("LOCALAPPDATA", ""),
                r"Microsoft\WindowsApps\winget.exe",
            )
        ],
    )
    if not winget:
        return False
    try:
        result = subprocess.run(
            [winget, "show", "--id", pkg, "--exact", "--accept-source-agreements"],
            capture_output=True,
            text=True,
            timeout=15,
            creationflags=0x08000000 if sys.platform == "win32" else 0,
        )
        out = (result.stdout + result.stderr).lower()
        if "no package found" in out or "не удалось найти" in out:
            return False
        return result.returncode == 0
    except Exception:
        return False


def _check_apt(pkg: str) -> bool:
    if not shutil.which("apt-cache"):
        return False
    try:
        result = subprocess.run(
            ["apt-cache", "show", pkg],
            capture_output=True,
            text=True,
            timeout=8,
        )
        return result.returncode == 0 and bool(result.stdout.strip())
    except Exception:
        return False


def _check_dnf(pkg: str) -> bool:
    if not shutil.which("dnf"):
        return False
    try:
        result = subprocess.run(
            ["dnf", "info", pkg],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.returncode == 0 and bool(result.stdout.strip())
    except Exception:
        return False


def _check_snap(pkg: str) -> bool:
    if not shutil.which("snap"):
        return False
    try:
        result = subprocess.run(
            ["snap", "info", pkg],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.returncode == 0
    except Exception:
        return False


def _is_available_for_os(item: dict, os_type: str) -> bool:
    """Есть ли у программы способ установки для текущей ОС."""
    download_url = str(item.get("download_url", "") or "").strip()
    if download_url:
        return True
    if os_type == "windows":
        return bool(
            str(item.get("choco", "") or "").strip()
            or str(item.get("winget", "") or "").strip()
        )
    if os_type == "linux":
        return bool(
            str(item.get("apt", "") or "").strip()
            or str(item.get("dnf", "") or "").strip()
            or str(item.get("snap", "") or "").strip()
        )
    return False


def run_tests(
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
    item_cb: Optional[Callable[[str, str, str], None]] = None,
) -> Dict[str, Union[int, List[str]]]:
    """Проверяет пакеты.

    progress_cb(current, total, name) — вызывается перед проверкой каждого пакета.
    item_cb(name, status, detail) — status: 'ok' | 'warning' | 'error'.
    """
    os_type = get_os()
    if os_type == "windows":
        main_key, fallback_key, fallback_name = "choco", "winget", "winget"
    elif os_type == "linux":
        main_key, fallback_key, fallback_name = "apt", "snap", "snap"
    else:
        print("Неизвестная ОС для тестов")
        return {
            "total": 0,
            "ok": 0,
            "warnings": 0,
            "errors": 0,
            "ok_list": [],
            "warn_list": [],
            "error_list": [],
        }

    # Отбираем только программы, доступные для текущей ОС
    to_check: List[Tuple[dict, str, str, str]] = []
    for item in CATALOG:
        if not _is_available_for_os(item, os_type):
            continue
        pkg_main = str(item.get(main_key, "") or "").strip()
        pkg_fallback = str(item.get(fallback_key, "") or "").strip()
        download_url = str(item.get("download_url", "") or "").strip()
        to_check.append((item, pkg_main, pkg_fallback, download_url))

    total = len(to_check)
    missing: List[str] = []
    warnings: List[str] = []
    ok_list: List[str] = []

    if progress_cb:
        progress_cb(0, total, "Подготовка…")

    print("\n--- НАЧАЛО ПРОВЕРКИ ПАКЕТОВ ---")
    for idx, (item, pkg_main, pkg_fallback, download_url) in enumerate(
        to_check, start=1
    ):
        name = item["name"]
        is_classic = item.get("snap_classic", False)

        if progress_cb:
            progress_cb(idx, total, name)

        print(f"Проверка: {name}...", end=" ", flush=True)

        # Программы с прямой загрузкой ZIP/EXE доступны сразу
        if not pkg_main and not pkg_fallback and download_url:
            print("✅ OK (прямая загрузка)")
            ok_list.append(name)
            if item_cb:
                item_cb(name, "ok", "прямая загрузка")
            continue

        if pkg_main:
            main_ok = (
                _cached_check(_check_choco, pkg_main)
                if os_type == "windows"
                else _cached_check(_check_apt, pkg_main) or _cached_check(_check_dnf, pkg_main)
            )
            if main_ok:
                print(f"✅ OK ({pkg_main})")
                ok_list.append(name)
                if item_cb:
                    item_cb(name, "ok", pkg_main)
                continue

        if pkg_fallback:
            fb_ok = (
                _cached_check(_check_winget, pkg_fallback)
                if os_type == "windows"
                else _cached_check(_check_snap, pkg_fallback)
            )
            if fb_ok:
                classic_info = (
                    " (требует --classic)" if is_classic and os_type == "linux" else ""
                )
                print(
                    f"⚠️ Найден только в {fallback_name} ({pkg_fallback}){classic_info}"
                )
                warnings.append(name)
                if item_cb:
                    item_cb(name, "warning", pkg_fallback)
                continue

        if not pkg_main and not pkg_fallback:
            print(f"❌ НЕ НАЙДЕН (нет кода для {os_type})")
        else:
            print(f"❌ НЕ НАЙДЕН (проверено: {pkg_main}, {pkg_fallback})")
        missing.append(name)
        if item_cb:
            item_cb(name, "error", pkg_main or pkg_fallback or "—")

    print("\n" + "=" * 50)
    print(f"Всего проверено: {total}")
    print(f"Найдено в основном репозитории: {len(ok_list)}")
    print(f"Найдено только в fallback: {len(warnings)}")
    print(f"Не найдено нигде: {len(missing)}")
    print("--- КОНЕЦ ПРОВЕРКИ ---\n")

    return {
        "total": total,
        "ok": len(ok_list),
        "warnings": len(warnings),
        "errors": len(missing),
        "ok_list": ok_list,
        "warn_list": warnings,
        "error_list": missing,
    }


def test_packages_exist() -> bool:
    result = run_tests()
    return result["errors"] == 0
