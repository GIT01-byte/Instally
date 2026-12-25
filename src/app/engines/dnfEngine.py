"""DnfEngine — установка пакетов через dnf (Fedora/RedOS/CentOS)."""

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

DNF_EXE = "/usr/bin/dnf"


def dnf_install(
    action: str,
    on_log: Optional[Callable[[str], None]] = None,
    on_progress: Optional[Callable[[int], None]] = None,
    packages: Optional[List[str]] = None,
    dnf_args: Optional[List[str]] = None,
    thread_name: str = "DnfWorker",
    cancel_event: Optional[threading.Event] = None,
) -> threading.Thread:
    packages_list = list(packages) if packages else []
    dnf_args_list = list(dnf_args) if dnf_args else []
    if "-y" not in dnf_args_list:
        dnf_args_list.append("-y")

    env = os.environ.copy()
    env["LANG"] = "C.UTF-8"
    env["LC_ALL"] = "C.UTF-8"

    already_pats = [
        r"already installed",
        r"is already installed",
        r"Nothing to do",
        r"Nothing to download",
    ]
    error_pats = [
        r"No match for argument",
        r"Error:",
        r"Failed:",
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
                on_log("[Dnf] Нет пакетов для установки.")
            return

        if on_progress:
            on_progress(0)

        success_count = 0
        fail_count = 0
        already_count = 0

        for i, package in enumerate(packages_list, start=1):
            if cancel_event and cancel_event.is_set():
                if on_log:
                    on_log(f"[Dnf] Установка {package} отменена.")
                break

            cmd = [DNF_EXE, action, package] + dnf_args_list

            rc = engine.run_process(
                cmd=cmd,
                package_label=package,
                package_index=i,
                package_total=total,
                progress_regex=r"\[\s*(\d+)\s*%\]",
                error_patterns=error_pats,
                already_installed_patterns=already_pats,
                env=env,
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
                    on_log(f"[Dnf] Установка {package} отменена.")
                break
            elif rc == RC_TIMEOUT:
                fail_count += 1
                current.failed_packages.append(package)
                current.timed_out = True
                if on_log:
                    on_log(f"[Dnf] Таймаут установки {package}.")
                break
            else:
                fail_count += 1
                current.failed_packages.append(package)

            if on_progress:
                on_progress(int((i / total) * 100))

        summary = (
            f"Dnf завершён. Установлено: {success_count}, "
            f"уже было: {already_count}, ошибок: {fail_count}."
        )
        logger.info(summary)
        if on_log:
            on_log(summary)

    thread = threading.Thread(target=worker, daemon=True, name=thread_name)
    thread.start()
    return thread
