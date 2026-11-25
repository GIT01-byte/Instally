"""SnapEngine — установка пакетов через snap (Linux)."""

from __future__ import annotations

import os
import shutil
import threading
from typing import Callable, List, Optional, Tuple, Union

from utils.logging import logger
from .baseEngine import InstallEngine, RC_ALREADY_INSTALLED, RC_CANCELLED


def _find_snap() -> Optional[str]:
    """Найти snap в PATH или по стандартному пути."""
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
    """Установить пакеты через snap в фоновом потоке.

    Args:
        action: "install" (другие действия snap не поддерживаются).
        on_log: колбэк для лога.
        on_progress: колбэк прогресса (0–100).
        packages: список пакетов (str или (name, is_classic)).
        snap_args: дополнительные аргументы snap.
        thread_name: имя потока.
        cancel_event: событие отмены.

    Returns:
        Поток с атрибутами failed_packages и already_installed.
    """
    # Нормализация: str -> (str, False)
    normalized: list[tuple[str, bool]] = []
    if packages:
        for p in packages:
            normalized.append(p if isinstance(p, tuple) else (p, False))

    args_list = list(snap_args) if snap_args else []

    # Паттерны для определения "уже установлено"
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

    engine = InstallEngine(timeout=120)

    def worker() -> None:
        total = len(normalized)
        current = threading.current_thread()
        current.failed_packages = []
        current.already_installed = []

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
                # snap не выдаёт проценты — прогресс по пакетам
                progress_regex=r"(\d+)\s*%",
                error_patterns=error_pats,
                already_installed_patterns=already_pats,
                cancel_event=cancel_event,
                on_log=on_log,
                on_progress=on_progress,
            )

            if rc == 0:
                success_count += 1
            elif rc == RC_ALREADY_INSTALLED:
                already_count += 1
                current.already_installed.append(pkg_name)
            elif rc == RC_CANCELLED:
                if on_log:
                    on_log(f"[Snap] Установка {pkg_name} отменена.")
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
