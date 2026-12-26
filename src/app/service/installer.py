"""Оркестратор установки: выбирает движок по ОС и запускает цепочки fallback."""

from __future__ import annotations

import platform
import shutil
import threading
from typing import Callable, List, Optional

from utils.logging import logger


def _detect_engine() -> str:
    system = platform.system().lower()
    if system == "windows":
        return "choco"
    if system == "linux":
        distro_id = ""
        try:
            with open("/etc/os-release", encoding="utf-8", errors="replace") as f:
                for line in f:
                    if line.startswith("ID="):
                        distro_id = line.split("=", 1)[1].strip().strip('"').lower()
                        break
        except FileNotFoundError:
            pass
        if distro_id in ("redos", "rhel", "centos", "fedora", "rocky", "almalinux"):
            return "dnf"
        if distro_id in ("debian", "ubuntu", "linuxmint", "pop", "kali"):
            return "apt"
        if shutil.which("dnf"):
            return "dnf"
        if shutil.which("apt-get"):
            return "apt"
        if shutil.which("snap"):
            return "snap"
    return "unknown"


def install(
    action: str,
    on_log: Optional[Callable[[str], None]] = None,
    on_progress: Optional[Callable[[int], None]] = None,
    packages: Optional[List[str]] = None,
    args: Optional[List[str]] = None,
    winget_mapping: Optional[dict] = None,
    snap_mapping: Optional[dict] = None,
    cancel_event: Optional[threading.Event] = None,
) -> threading.Thread:
    engine = _detect_engine()
    logger.info("[Installer] Выбран движок: {}", engine)

    if engine == "choco":
        from engines.chocoEngine import choco_install
        from engines.wingetEngine import winget_install

        def chain_worker() -> None:
            current = threading.current_thread()
            current.failed_packages = []
            current.already_installed = []
            current.install_path = ""
            current.timed_out = False

            pkgs = list(packages) if packages else []
            if not pkgs:
                return

            choco_thread = choco_install(
                action=action,
                on_log=on_log,
                on_progress=on_progress,
                packages=pkgs,
                choco_args=args,
                cancel_event=cancel_event,
            )
            choco_thread.join()

            current.install_path = getattr(choco_thread, "install_path", "")

            failed = getattr(choco_thread, "failed_packages", [])
            already = getattr(choco_thread, "already_installed", [])
            current.already_installed = already
            current.timed_out = getattr(choco_thread, "timed_out", False)

            if not failed or (cancel_event and cancel_event.is_set()):
                return

            winget_pkgs = [
                winget_mapping[p] if winget_mapping and p in winget_mapping else p
                for p in failed
            ]
            if on_log:
                on_log("[Choco упал] Запуск Winget...")

            winget_thread = winget_install(
                action="install",
                on_log=on_log,
                on_progress=on_progress,
                packages=winget_pkgs,
                cancel_event=cancel_event,
            )
            winget_thread.join()

            current.failed_packages = getattr(winget_thread, "failed_packages", [])
            current.timed_out = getattr(winget_thread, "timed_out", False)
            if getattr(winget_thread, "install_path", ""):
                current.install_path = winget_thread.install_path

        thread = threading.Thread(target=chain_worker, daemon=True, name="ChainWorker")
        thread.start()
        return thread

    if engine == "apt":
        from engines.aptEngine import apt_install
        from engines.snapEngine import snap_install

        def apt_chain_worker() -> None:
            current = threading.current_thread()
            current.failed_packages = []
            current.already_installed = []
            current.install_path = ""
            current.timed_out = False

            pkgs = list(packages) if packages else []
            if not pkgs:
                return

            apt_thread = apt_install(
                action=action,
                on_log=on_log,
                on_progress=on_progress,
                packages=pkgs,
                apt_args=args,
                cancel_event=cancel_event,
            )
            apt_thread.join()

            failed = getattr(apt_thread, "failed_packages", [])
            already = getattr(apt_thread, "already_installed", [])
            current.already_installed = already
            current.install_path = getattr(apt_thread, "install_path", "")
            current.timed_out = getattr(apt_thread, "timed_out", False)

            if not failed or (cancel_event and cancel_event.is_set()):
                current.failed_packages = list(failed)
                return

            snap_pkgs = []
            for p in failed:
                if snap_mapping and p in snap_mapping:
                    data = snap_mapping[p]
                    if isinstance(data, tuple):
                        snap_name, is_classic = data
                        if snap_name:
                            snap_pkgs.append((snap_name, is_classic))
                    elif isinstance(data, str) and data:
                        snap_pkgs.append((data, False))
                else:
                    snap_pkgs.append((p, False))

            if not snap_pkgs:
                current.failed_packages = list(failed)
                return

            if on_log:
                on_log("[Apt упал] Запуск Snap...")

            snap_thread = snap_install(
                action="install",
                on_log=on_log,
                on_progress=on_progress,
                packages=snap_pkgs,
                cancel_event=cancel_event,
            )
            snap_thread.join()

            current.failed_packages = getattr(snap_thread, "failed_packages", [])
            current.timed_out = getattr(snap_thread, "timed_out", False)
            if getattr(snap_thread, "install_path", ""):
                current.install_path = snap_thread.install_path

        thread = threading.Thread(
            target=apt_chain_worker, daemon=True, name="AptSnapWorker"
        )
        thread.start()
        return thread

    if engine == "snap":
        from engines.snapEngine import snap_install

        snap_pkgs = []
        if packages:
            for p in packages:
                if snap_mapping and p in snap_mapping:
                    data = snap_mapping[p]
                    snap_pkgs.append(data if isinstance(data, tuple) else (data, False))
                else:
                    snap_pkgs.append((p, False))

        return snap_install(
            action=action,
            on_log=on_log,
            on_progress=on_progress,
            packages=snap_pkgs,
            snap_args=args,
            cancel_event=cancel_event,
        )

    if engine == "dnf":
        from engines.dnfEngine import dnf_install

        return dnf_install(
            action=action,
            on_log=on_log,
            on_progress=on_progress,
            packages=packages,
            dnf_args=args,
            cancel_event=cancel_event,
        )

    if on_log:
        on_log("ОС не поддерживается")
    dummy = threading.Thread(target=lambda: None, daemon=True)
    dummy.failed_packages = packages or []
    dummy.already_installed = []
    dummy.install_path = ""
    dummy.timed_out = False
    dummy.start()
    return dummy


def clear_cache() -> None:
    engine = _detect_engine()
    if engine == "choco":
        from engines.chocoEngine import clear_choco_cache

        return clear_choco_cache()
    if engine == "apt":
        from engines.aptEngine import clear_apt_cache

        return clear_apt_cache()
    if engine == "dnf":
        from engines.dnfEngine import clear_dnf_cache

        return clear_dnf_cache()
    if engine == "snap":
        logger.info("[Snap] Очистка кэша не требуется.")
