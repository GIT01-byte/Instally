
from __future__ import annotations
from typing import Callable, List, Optional
import os
import subprocess
import threading
import shutil
from pathlib import Path

from utils.logging import logger
from .baseEngine import (
    InstallEngine,
    DEFAULT_ENGINE_TIMEOUT,
    DEFAULT_ENGINE_STARTUP_TIMEOUT,
    RC_ALREADY_INSTALLED,
    RC_CANCELLED,
    RC_TIMEOUT,
)

_CHOCO_LOCK = threading.Lock()
_CHOCO_EXE_CACHE: Optional[str] = None

CHOCO_DEFAULT_PATH = r"C:\ProgramData\chocolatey\bin\choco.exe"
CHOCO_VALIDATION_TIMEOUT = 10
CHOCO_INSTALL_TIMEOUT = 180
CREATE_NO_WINDOW = 0x08000000


def _is_valid_choco(exe: str) -> bool:
    """Проверить, что choco.exe существует и действительно отвечает на -v."""
    if not exe or not Path(exe).is_file():
        return False

    try:
        result = subprocess.run(
            [exe, "-v"],
            capture_output=True,
            text=True,
            timeout=CHOCO_VALIDATION_TIMEOUT,
            creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0,
            check=False,
        )
        return result.returncode == 0 and bool(
            (result.stdout or result.stderr or "").strip()
        )
    except (OSError, subprocess.SubprocessError):
        return False


def find_choco() -> Optional[str]:
    """Найти рабочий Chocolatey: сначала PATH, затем стандартный путь."""
    choco = shutil.which("choco")
    if choco and _is_valid_choco(choco):
        return choco

    if Path(CHOCO_DEFAULT_PATH).is_file() and _is_valid_choco(CHOCO_DEFAULT_PATH):
        return CHOCO_DEFAULT_PATH

    return None


def _is_admin_windows() -> bool:
    """Проверить наличие прав администратора Windows."""
    if os.name != "nt":
        return False
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def ensure_choco() -> Optional[str]:
    """
    Проверяет Chocolatey при каждом вызове.
    Если он отсутствует, пытается установить его только в Windows
    и только при наличии прав администратора.
    Возвращает путь к choco.exe либо None.
    """
    global _CHOCO_EXE_CACHE

    # Кэш не считается достоверным: проверяем работоспособность при каждом вызове.
    if _CHOCO_EXE_CACHE and _is_valid_choco(_CHOCO_EXE_CACHE):
        logger.info("[Choco] Найден в кэше и прошёл проверку: {}", _CHOCO_EXE_CACHE)
        return _CHOCO_EXE_CACHE

    _CHOCO_EXE_CACHE = None

    choco = find_choco()
    if choco:
        _CHOCO_EXE_CACHE = choco
        logger.info("[Choco] Найден: {}", choco)
        return choco

    if os.name != "nt":
        logger.warning("[Choco] Не Windows — установка Chocolatey не выполняется.")
        return None

    if not _is_admin_windows():
        logger.warning(
            "[Choco] Нет прав администратора — установить Chocolatey нельзя."
        )
        return None

    with _CHOCO_LOCK:
        # Повторная проверка нужна на случай параллельной установки другим потоком.
        choco = find_choco()
        if choco:
            _CHOCO_EXE_CACHE = choco
            logger.info("[Choco] Уже установлен другим потоком: {}", choco)
            return choco

        logger.info("[Choco] Не найден — устанавливаю...")
        install_cmd = (
            "Set-ExecutionPolicy Bypass -Scope Process -Force; "
            "[System.Net.ServicePointManager]::SecurityProtocol = "
            "[System.Net.ServicePointManager]::SecurityProtocol -bor 3072; "
            "iex ((New-Object System.Net.WebClient).DownloadString("
            "'https://community.chocolatey.org/install.ps1'))"
        )

        try:
            result = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-Command",
                    install_cmd,
                ],
                capture_output=True,
                text=True,
                timeout=CHOCO_INSTALL_TIMEOUT,
                creationflags=CREATE_NO_WINDOW,
                check=False,
            )
        except subprocess.TimeoutExpired:
            logger.error("[Choco] Таймаут установки Chocolatey (180 секунд).")
            return None
        except OSError as exc:
            logger.error("[Choco] Не удалось запустить PowerShell: {}", exc)
            return None
        except Exception as exc:
            logger.error("[Choco] Ошибка установки: {}", exc)
            return None

        if result.returncode != 0:
            details = (result.stderr or result.stdout or "").strip()
            logger.error(
                "[Choco] Установщик завершился с кодом {}. {}",
                result.returncode,
                details[-1000:],
            )

        # После установки повторно ищем исполняемый файл и проверяем choco -v.
        choco = find_choco()
        if choco:
            _CHOCO_EXE_CACHE = choco
            logger.info("[Choco] Установлен и проверен: {}", choco)
            return choco

        logger.error("[Choco] После установки Chocolatey не найден или не запускается.")
        return None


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
                on_log("[Choco] Нет пакетов для установки.")
            return

        if on_log:
            on_log("Проверяю Choco...")
        if on_progress:
            on_progress(0)

        try:
            choco_exe = ensure_choco()
        except Exception as e:
            logger.exception("[Choco] Ошибка проверки или установки: {}", e)
            choco_exe = None

        if not choco_exe:
            current.failed_packages = packages_list
            if on_log:
                on_log(
                    "[Choco] Chocolatey недоступен — "
                    "пакеты переданы как неустановленные для fallback."
                )
            return

        success_count = 0
        fail_count = 0
        already_count = 0

        for i, package in enumerate(packages_list, start=1):
            if cancel_event and cancel_event.is_set():
                if on_log:
                    on_log(f"[Choco] Установка {package} отменена.")
                break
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
