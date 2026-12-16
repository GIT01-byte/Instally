from typing import Callable, List, Optional
import subprocess
import threading
import shutil
from pathlib import Path

from utils.logging import logger
from .baseEngine import (
    InstallEngine,
    RC_ALREADY_INSTALLED,
    RC_CANCELLED,
    RC_TIMEOUT,
)

_CHOCO_EXE_CACHE: Optional[str] = None


def ensure_choco() -> str:
    """Найти или установить Chocolatey, вернуть путь к choco.exe."""
    global _CHOCO_EXE_CACHE
    if _CHOCO_EXE_CACHE:
        return _CHOCO_EXE_CACHE

    choco = shutil.which("choco") or (
        str(Path(r"C:\ProgramData\chocolatey\bin\choco.exe"))
        if Path(r"C:\ProgramData\chocolatey\bin\choco.exe").exists()
        else None
    )
    if choco:
        _CHOCO_EXE_CACHE = choco
        return choco

    logger.info("[Choco] Устанавливаю системный...")
    install_cmd = (
        "Set-ExecutionPolicy Bypass -Scope Process -Force; "
        "[System.Net.ServicePointManager]::SecurityProtocol = "
        "[System.Net.ServicePointManager]::SecurityProtocol -bor 3072; "
        "iex ((New-Object System.Net.WebClient).DownloadString("
        "'https://community.chocolatey.org/install.ps1'))"
    )
    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            install_cmd,
        ],
        creationflags=0x08000000,
    )

    choco = shutil.which("choco")
    if not choco:
        raise RuntimeError("Choco не установлен.")
    _CHOCO_EXE_CACHE = choco
    return choco


def choco_install(
    action: str,
    on_log: Optional[Callable[[str], None]] = None,
    on_progress: Optional[Callable[[int], None]] = None,
    packages: Optional[List[str]] = None,
    choco_args: Optional[List[str]] = None,
    thread_name: str = "ChocoWorker",
    cancel_event: Optional[threading.Event] = None,
) -> threading.Thread:
    """Установить пакеты через Chocolatey в фоновом потоке."""
    packages_list = list(packages) if packages else []
    choco_args_list = list(choco_args) if choco_args else []
    if "-y" not in choco_args_list:
        choco_args_list.append("-y")

    error_pats = [
        r"404\s+Not\s+Found",
        r"remote file either doesn't exist",
        r"\(404\)",
        r"The remote server returned an error",
    ]
    already_pats: List[str] = (
        [] if "--force" in choco_args_list else [r"already installed"]
    )

    engine = InstallEngine(timeout=120)

    def worker() -> None:
        total = len(packages_list)
        current = threading.current_thread()
        current.failed_packages = []
        current.already_installed = []
        current.install_path = ""
        current.timed_out = False

        if total == 0:
            if on_log:
                on_log("[Choco] Нет пакетов для установки.")
            return

        if on_log:
            on_log("Проверяю Choco...")
        if on_progress:
            on_progress(0)

        try:
            choco_exe = ensure_choco()
        except Exception as e:
            current.failed_packages = packages_list
            if on_log:
                on_log(f"[Choco] Ошибка установки: {e}")
            return

        success_count = 0
        fail_count = 0
        already_count = 0

        for i, package in enumerate(packages_list, start=1):
            cmd = [choco_exe, action, package] + choco_args_list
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
                    on_log(f"[Choco] Установка {package} отменена.")
                break
            elif rc == RC_TIMEOUT:
                fail_count += 1
                current.failed_packages.append(package)
                current.timed_out = True
                if on_log:
                    on_log(f"[Choco] Таймаут установки {package}.")
                break
            else:
                fail_count += 1
                current.failed_packages.append(package)

            if on_progress:
                on_progress(int((i / total) * 100))

        summary = (
            f"Готово. Установлено: {success_count}, "
            f"уже было: {already_count}, ошибок: {fail_count}."
        )
        logger.info(summary)
        if on_log:
            on_log(summary)

    thread = threading.Thread(target=worker, daemon=True, name=thread_name)
    thread.start()
    return thread


def clear_choco_cache() -> None:
    try:
        choco_exe = ensure_choco()
        subprocess.run(
            [choco_exe, "cache", "remove", "--all", "-y"],
            creationflags=0x08000000,
        )
    except Exception:
        pass
