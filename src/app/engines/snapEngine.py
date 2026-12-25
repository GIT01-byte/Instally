"""SnapEngine — установка пакетов через snap (Linux)."""

from __future__ import annotations

import os
import shutil
import threading
from typing import Callable, List, Optional, Tuple, Union

from utils.logging import logger
from .baseEngine import (
    InstallEngine,
    DEFAULT_ENGINE_TIMEOUT,
    DEFAULT_ENGINE_STARTUP_TIMEOUT,
    RC_ALREADY_INSTALLED,
    RC_CANCELLED,
    RC_TIMEOUT,
)


def _find_snap() -> Optional[str]:
    snap = shutil.which("snap")
    if snap:
        return snap
    if os.path.exists("/usr/bin/snap"):
        return "/usr/bin/snap"
    return None


def snap_install(
    action: str,
    on_log: Optional[Callable[[str], None]] = None,
    on_progress: Optional[Callable[[int], None]] = None,
    packages: Optional[List[Union[str, Tuple[str, bool]]]] = None,
    snap_args: Optional[List[str]] = None,
    thread_name: str = "SnapWorker",
    cancel_event: Optional[threading.Event] = None,
) -> threading.Thread:
    normalized: list[tuple[str, bool]] = []
    if packages:
        for p in packages:
            normalized.append(p if isinstance(p, tuple) else (p, False))

    args_list = list(snap_args) if snap_args else []

    already_pats = [
        r"already installed",
        r"is already installed",
        r"snap .* is already installed",
    ]
    error_pats = [
        r"error:",
        r"failed to install",
        r"not found",
    ]

    engine = InstallEngine(
        timeout=DEFAULT_ENGINE_TIMEOUT,
        startup_timeout=DEFAULT_ENGINE_STARTUP_TIMEOUT,
    )

    def worker() -> None:
        total = len(normalized)
        current = threading.current_thread()
        current.failed_packages = []
        current.already_installed = []
        current.install_path = ""
        current.timed_out = False

        if total == 0:
            if on_log:
                on_log("[Snap] Нет пакетов для установки.")
            return

        if on_progress:
            on_progress(0)

        snap_exe = _find_snap()
        if not snap_exe:
            logger.error("snap не найден.")
            current.failed_packages = [p[0] for p in normalized]
            if on_log:
                on_log("[Snap] snap не найден в системе. Установите snapd.")
            return

        success_count = 0
        fail_count = 0
        already_count = 0

        for i, (pkg_name, is_classic) in enumerate(normalized, start=1):
            if cancel_event and cancel_event.is_set():
                if on_log:
                    on_log(f"[Snap] Установка {pkg_name} отменена.")
                break

            cmd = [snap_exe, action, pkg_name]
            if is_classic and "--classic" not in args_list:
                cmd.append("--classic")
            cmd.extend(args_list)

            rc = engine.run_process(
                cmd=cmd,
                package_label=pkg_name,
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

            if rc == 0:
                success_count += 1
            elif rc == RC_ALREADY_INSTALLED:
                already_count += 1
                current.already_installed.append(pkg_name)
            elif rc == RC_CANCELLED:
                if on_log:
                    on_log(f"[Snap] Установка {pkg_name} отменена.")
                break
            elif rc == RC_TIMEOUT:
                fail_count += 1
                current.failed_packages.append(pkg_name)
                current.timed_out = True
                if on_log:
                    on_log(f"[Snap] Таймаут установки {pkg_name}.")
                break
            else:
                fail_count += 1
                current.failed_packages.append(pkg_name)

            if on_progress:
                on_progress(int((i / total) * 100))

        summary = (
            f"Snap завершён. Установлено: {success_count}, "
            f"уже было: {already_count}, ошибок: {fail_count}."
        )
        logger.info(summary)
        if on_log:
            on_log(summary)

    thread = threading.Thread(target=worker, daemon=True, name=thread_name)
    thread.start()
    return thread
