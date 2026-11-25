"""ZipEngine — скачивание и распаковка ZIP-архивов (UI-agnostic)."""

from __future__ import annotations

import os
import sys
import urllib.error
import urllib.request
import threading
import zipfile
from pathlib import Path
from typing import Callable, Optional

from utils.logging import logger


def download_and_extract_zip(
    url: str,
    app_name: str,
    on_log: Optional[Callable[[str], None]] = None,
    on_progress: Optional[Callable[[int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> threading.Thread:
    """Скачать ZIP с `url`, распаковать в Downloads/Instally_Apps/<app_name>."""

    def emit_log(text: str) -> None:
        if on_log:
            try:
                on_log(text)
            except Exception:
                pass

    def emit_progress(value: int) -> None:
        if on_progress:
            try:
                on_progress(value)
            except Exception:
                pass

    def worker() -> None:
        downloads_dir = Path.home() / "Downloads" / "Instally_Apps" / app_name
        zip_path = downloads_dir / f"{app_name}.zip"

        try:
            downloads_dir.mkdir(parents=True, exist_ok=True)
            emit_log(f"Скачивание {app_name}...")
            emit_progress(0)

            def report_hook(block_num: int, block_size: int, total_size: int) -> None:
                if cancel_event and cancel_event.is_set():
                    raise InterruptedError("Скачивание отменено пользователем.")
                if total_size > 0:
                    read_so_far = block_num * block_size
                    emit_progress(min(100, int(read_so_far * 100 / total_size)))

            urllib.request.urlretrieve(url, zip_path, reporthook=report_hook)

            if cancel_event and cancel_event.is_set():
                raise InterruptedError("Скачивание отменено пользователем.")

            emit_log("Распаковка архива...")
            with zipfile.ZipFile(zip_path, "r") as zip_ref:
                zip_ref.extractall(downloads_dir)

            os.remove(zip_path)
            emit_log("Готово! Папка открыта.")
            emit_progress(100)

            if sys.platform == "win32":
                os.startfile(downloads_dir)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                os.system(f'open "{downloads_dir}"')
            else:
                os.system(f'xdg-open "{downloads_dir}"')

        except InterruptedError:
            logger.info("[ZIP] Скачивание '{}' прервано пользователем.", app_name)
            emit_log("Отменено пользователем.")
            if zip_path.exists():
                try:
                    os.remove(zip_path)
                except Exception:
                    pass

        except urllib.error.URLError as e:
            logger.error("[ZIP] Ошибка сети для '{}': {}", app_name, e.reason)
            emit_log(f"Ошибка сети: {e.reason}")

        except zipfile.BadZipFile:
            logger.error("[ZIP] Файл '{}.zip' повреждён.", app_name)
            emit_log("Ошибка: скачанный файл повреждён.")
            if zip_path.exists():
                try:
                    os.remove(zip_path)
                except Exception:
                    pass

        except PermissionError as e:
            logger.error("[ZIP] Нет прав для '{}': {}", app_name, e)
            emit_log("Ошибка: нет прав на запись в папку.")

        except Exception as e:
            logger.exception("[ZIP] Неизвестная ошибка для '{}': {}", app_name, e)
            emit_log(f"Критическая ошибка: {e}")

    thread = threading.Thread(target=worker, daemon=True, name=f"ZipWorker-{app_name}")
    thread.start()
    return thread
