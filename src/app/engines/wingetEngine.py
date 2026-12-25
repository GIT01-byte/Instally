"""WingetEngine — установка пакетов через winget (Windows)."""

from __future__ import annotations

import os
import shutil
import threading
from typing import Callable, List, Optional

from utils.logging import logger
from .baseEngine import (
    InstallEngine,
    DEFAULT_ENGINE_TIMEOUT,
    DEFAULT_ENGINE_STARTUP_TIMEOUT,
    RC_ALREADY_INSTALLED,
    RC_CANCELLED,
    RC_TIMEOUT,
)


def _find_winget() -> Optional[str]:
    """Найти winget в PATH или по стандартному пути."""
    winget = shutil.which("winget")
    if winget:
        return winget
    appdata = os.environ.get("LOCALAPPDATA", "")
    if appdata:
        path = os.path.join(appdata, r"Microsoft\WindowsApps\winget.exe")
        if os.path.exists(path):
            return path
    return None


def winget_install(
    action: str,
    on_log: Optional[Callable[[str], None]] = None,
    on_progress: Optional[Callable[[int], None]] = None,
    packages: Optional[List[str]] = None,
    winget_args: Optional[List[str]] = None,
    thread_name: str = "WingetWorker",
    cancel_event: Optional[threading.Event] = None,
) -> threading.Thread:
    """Установить пакеты через winget в фоновом потоке."""
    packages_list = list(packages) if packages else []
    default_args = [
        "--silent",
        "--accept-package-agreements",
        "--accept-source-agreements",
    ]
    cmd_args = default_args + (list(winget_args) if winget_args else [])

    already_pats = [
        r"already installed",
        r"уже установлен",
        r"No applicable installer",
        r"No newer package version",
    ]
    error_pats = [
        r"404\s+Not\s+Found",
        r"No package found",
        r"Не удалось найти",
        r"failed",
    ]

    engine = InstallEngine(
        timeout=DEFAULT_ENGINE_TIMEOUT,
        startup_timeout=DEFAULT_ENGINE_STARTUP_TIMEOUT,
    )

    def worker() -> None:
        total = len(packages_list)
        current = threading.current_thread()
        current.failed_packages = []
        current.already_installed = []
        current.install_path = ""
        current.timed_out = False

        if total == 0:
            if on_log:
                on_log("[Winget] Нет пакетов для установки.")
            return

        if on_progress:
            on_progress(0)

        winget_exe = _find_winget()
        if not winget_exe:
            logger.error("winget.exe не найден.")
            current.failed_packages = packages_list
            if on_log:
                on_log("[Winget] winget.exe не найден. Установите App Installer.")
            return

        success_count = 0
        fail_count = 0
        already_count = 0

        for i, package in enumerate(packages_list, start=1):
            if cancel_event and cancel_event.is_set():
                if on_log:
                    on_log(f"[Winget] Установка {package} отменена.")
                break

            cmd = [winget_exe, action, "--id", package] + cmd_args

            rc = engine.run_process(
                cmd=cmd,
                package_label=package,
                package_index=i,
                package_total=total,
                progress_regex=r"(\d+)\s*%",
                error_patterns=error_pats,
                already_installed_patterns=already_pats,
                cancel_event=cancel_event,
                on_log=on_log,
                on_progress=on_progress,
            )

            if getattr(engine, "last_install_path", ""):
                current.install_path = engine.last_install_path

            if rc in (0, 3010):
                success_count += 1
            elif rc == RC_ALREADY_INSTALLED:
                already_count += 1
                current.already_installed.append(package)
            elif rc == RC_CANCELLED:
                if on_log:
                    on_log(f"[Winget] Установка {package} отменена.")
                break
            elif rc == RC_TIMEOUT:
                fail_count += 1
                current.failed_packages.append(package)
                current.timed_out = True
                if on_log:
                    on_log(f"[Winget] Таймаут установки {package}.")
                break
            else:
                fail_count += 1
                current.failed_packages.append(package)

            if on_progress:
                on_progress(int((i / total) * 100))

        summary = (
            f"Winget завершён. Установлено: {success_count}, "
            f"уже было: {already_count}, ошибок: {fail_count}."
        )
        logger.info(summary)
        if on_log:
            on_log(summary)

    thread = threading.Thread(target=worker, daemon=True, name=thread_name)
    thread.start()
    return thread
