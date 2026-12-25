"""AptEngine — установка пакетов через apt-get (Debian/Ubuntu)."""

from __future__ import annotations

import os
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

APT_EXE = "/usr/bin/apt-get"


def apt_install(
    action: str,
    on_log: Optional[Callable[[str], None]] = None,
    on_progress: Optional[Callable[[int], None]] = None,
    packages: Optional[List[str]] = None,
    apt_args: Optional[List[str]] = None,
    thread_name: str = "AptWorker",
    cancel_event: Optional[threading.Event] = None,
) -> threading.Thread:
    packages_list = list(packages) if packages else []
    apt_args_list = list(apt_args) if apt_args else []

    if "-y" not in apt_args_list and "--yes" not in apt_args_list:
        apt_args_list.append("-y")
    if "-o" not in apt_args_list:
        apt_args_list.extend(
            [
                "-o",
                "Dpkg::Options::=--force-confnew",
                "-o",
                "Dpkg::Options::=--force-confdef",
            ]
        )

    env = os.environ.copy()
    env["DEBIAN_FRONTEND"] = "noninteractive"
    env["LANG"] = "C.UTF-8"
    env["LC_ALL"] = "C.UTF-8"

    already_pats = [
        r"already the newest version",
        r"is already the newest",
        r"0 upgraded, 0 newly installed",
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
                on_log("[Apt] Нет пакетов для установки.")
            return

        if on_progress:
            on_progress(0)

        rc_update = engine.run_process(
            cmd=[APT_EXE, "update"],
            package_label="update",
            package_index=1,
            package_total=1,
            env=env,
            cancel_event=cancel_event,
            on_log=on_log,
            on_progress=on_progress,
        )
        if rc_update not in (0, RC_CANCELLED) and on_log:
            on_log("[Apt] apt-get update завершился с ошибкой, продолжаем...")

        success_count = 0
        fail_count = 0
        already_count = 0

        for idx, pkg in enumerate(packages_list, start=1):
            if cancel_event and cancel_event.is_set():
                if on_log:
                    on_log(f"[Apt] Установка {pkg} отменена.")
                break

            cmd = [APT_EXE, action, pkg] + apt_args_list
            rc = engine.run_process(
                cmd=cmd,
                package_label=pkg,
                package_index=idx,
                package_total=total,
                progress_regex=r"(\d+)\s*%",
                already_installed_patterns=already_pats,
                env=env,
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
                current.already_installed.append(pkg)
            elif rc == RC_CANCELLED:
                if on_log:
                    on_log(f"[Apt] Установка {pkg} отменена.")
                break
            elif rc == RC_TIMEOUT:
                fail_count += 1
                current.failed_packages.append(pkg)
                current.timed_out = True
                if on_log:
                    on_log(f"[Apt] Таймаут установки {pkg}.")
                break
            else:
                fail_count += 1
                current.failed_packages.append(pkg)

            if on_progress:
                on_progress(int((idx / total) * 100))

        summary = (
            f"Apt завершён. Установлено: {success_count}, "
            f"уже было: {already_count}, ошибок: {fail_count}."
        )
        logger.info(summary)
        if on_log:
            on_log(summary)

    thread = threading.Thread(target=worker, daemon=True, name=thread_name)
    thread.start()
    return thread
