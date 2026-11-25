"""Тест наличия пакетов в репозиториях (Choco/Winget для Windows, Apt/Snap для Linux)."""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Union

# Корень src в sys.path для импорта app.data.catalog
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from data.catalog import CATALOG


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
            timeout=20,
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
                os.environ.get("LOCALAPPDATA", ""), r"Microsoft\WindowsApps\winget.exe"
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
            timeout=30,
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
            ["apt-cache", "show", pkg], capture_output=True, text=True, timeout=10
        )
        return result.returncode == 0 and bool(result.stdout.strip())
    except Exception:
        return False


def _check_snap(pkg: str) -> bool:
    if not shutil.which("snap"):
        return False
    try:
        result = subprocess.run(
            ["snap", "info", pkg], capture_output=True, text=True, timeout=15
        )
        return result.returncode == 0
    except Exception:
        return False


def run_tests() -> Dict[str, Union[int, List[str]]]:
    """
    Запускает тесты и возвращает структурированный результат.
    API Контракт:
    {
        "total": int,
        "ok": int,
        "warnings": int,
        "errors": int,
        "ok_list": List[str],
        "warn_list": List[str],
        "error_list": List[str]
    }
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

    missing = []
    warnings = []
    ok_list = []
    total = 0

    print("\n--- НАЧАЛО ПРОВЕРКИ ПАКЕТОВ ---")
    for item in CATALOG:
        name = item["name"]
        pkg_main = item.get(main_key, "").strip()
        pkg_fallback = item.get(fallback_key, "").strip()
        is_classic = item.get("snap_classic", False)

        if not pkg_main and not pkg_fallback:
            continue

        total += 1
        print(f"Проверка: {name}...", end=" ", flush=True)

        main_ok = False
        if pkg_main:
            main_ok = (
                _check_choco(pkg_main) if os_type == "windows" else _check_apt(pkg_main)
            )
            if main_ok:
                print(f"✅ OK ({pkg_main})")
                ok_list.append(name)
                continue

        if pkg_fallback:
            fb_ok = (
                _check_winget(pkg_fallback)
                if os_type == "windows"
                else _check_snap(pkg_fallback)
            )
            if fb_ok:
                classic_info = (
                    " (требует --classic)" if is_classic and os_type == "linux" else ""
                )
                print(
                    f"⚠️ Найден только в {fallback_name} ({pkg_fallback}){classic_info}"
                )
                warnings.append(name)
                continue

        if not pkg_main:
            print(f"❌ НЕ НАЙДЕН (нет кода для {os_type})")
        else:
            print(f"❌ НЕ НАЙДЕН (проверено: {pkg_main}, {pkg_fallback})")
        missing.append(name)

    print("=" * 50)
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


# Оставляем для обратной совместимости с CLI
def test_packages_exist() -> bool:
    result = run_tests()
    return result["errors"] == 0
