from __future__ import annotations

from typing import Callable
import os
import sys
import subprocess
import threading
import traceback
import re
import time
import queue

from utils.logging import logger

RC_CANCELLED = -1
RC_ALREADY_INSTALLED = -2
RC_TIMEOUT = -3
RC_CUSTOM_ERROR = -404
DEFAULT_TIMEOUT = 120
DEFAULT_STARTUP_TIMEOUT = 60
DEFAULT_ENGINE_TIMEOUT = 30
DEFAULT_ENGINE_STARTUP_TIMEOUT = 90
PROCESS_POLL_INTERVAL = 1.0


class InstallEngine:
    """Базовый класс для всех пакетных менеджеров.

    Таймаут разделён на две фазы:
      * startup_timeout — сколько ждать ПЕРВУЮ строку вывода от процесса.
        Пока процесс молчит и не сказал ни слова, действует этот (щедрый) лимит.
      * timeout — inactivity-таймаут ПОСЛЕ того как вывод пошёл.
        Сбрасывается на каждой строке; если процесс замолчал дольше — убиваем.
    """

    def __init__(
        self,
        timeout: int = DEFAULT_TIMEOUT,
        startup_timeout: int = DEFAULT_STARTUP_TIMEOUT,
    ) -> None:
        self.timeout = timeout
        self.startup_timeout = startup_timeout
        self.last_install_path = ""

    def _get_console_encoding(self) -> str:
        try:
            import locale

            enc = locale.getpreferredencoding(False)
            if enc:
                return enc
        except Exception:
            pass
        return "utf-8"

    def _emit_log(self, text: str | None, on_log: Callable[[str], None] | None) -> None:
        if text is None or on_log is None:
            return
        try:
            on_log(text)
        except Exception:
            pass

    def _emit_progress(
        self, percent: int | None, on_progress: Callable[[int], None] | None
    ) -> None:
        if percent is None or on_progress is None:
            return
        try:
            on_progress(percent)
        except Exception:
            pass

    def run_process(
        self,
        cmd: list[str],
        package_label: str = "",
        package_index: int = 1,
        package_total: int = 1,
        progress_regex: str = r"(\d+)\s*%",
        error_patterns: list[str] | None = None,
        already_installed_patterns: list[str] | None = None,
        env: dict[str, str] | None = None,
        cancel_event: threading.Event | None = None,
        on_log: Callable[[str], None] | None = None,
        on_progress: Callable[[int], None] | None = None,
    ) -> int:
        """Выполнить команду с потоковой передачей лога и прогресса."""
        prefix = f"[{package_index}/{package_total}] {package_label}".strip()
        logger.info("Запуск ({}): {}", prefix, " ".join(cmd))

        self.last_install_path = ""
        self._emit_log(f"{prefix}: Запуск...", on_log)

        # Регулярное выражение для поиска пути установки в логах установщиков
        path_regex = re.compile(
            r"""(?ix)
    (?:
        install\ location
      | installing\ to
      | target\ directory
      | installed\ to
      | install\ dir
      | deployed\ to
      | directory
      | package\ installed\ to     # apt/dpkg иногда
      | unpacking\ to              # dpkg
    )
    \s*[:\-]?\s*
    ['"]?
    (?P<path>
        [A-Z]:\\[^\r\n'"]+        # Windows: C:\...
      | /(?:[^\s'"]+/)*[^\s'"]+   # Unix: /usr/bin/..., /snap/...
    )
    ['"]?
    """,
            re.VERBOSE,
        )

        try:
            CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                text=True,
                encoding=self._get_console_encoding(),
                errors="replace",
                creationflags=CREATE_NO_WINDOW,
                env=env,
            )

            output_queue: queue.Queue[str] = queue.Queue()

            def enqueue_output(out, q):
                try:
                    for line in iter(out.readline, ""):
                        q.put(line)
                    out.close()
                except Exception:
                    pass

            t_reader = threading.Thread(
                target=enqueue_output,
                args=(process.stdout, output_queue),
                daemon=True,
            )
            t_reader.start()

            progress_re = re.compile(progress_regex)
            compiled_errors = [re.compile(p, re.I) for p in (error_patterns or [])]
            compiled_already = [
                re.compile(p, re.I) for p in (already_installed_patterns or [])
            ]

            # last_activity = None означает, что процесс ещё не выдал ни строки.
            # В этом состоянии действует startup_timeout; как только пришла
            # первая строка — переключаемся на inactivity-таймаут (self.timeout).
            last_activity: float | None = None
            process_started_at = time.time()
            has_custom_error = False
            is_already_installed = False

            while True:
                if cancel_event and cancel_event.is_set():
                    logger.warning("Задача отменена. Убиваем {}.", prefix)
                    self._kill_process(process)
                    return RC_CANCELLED

                try:
                    line = output_queue.get(timeout=PROCESS_POLL_INTERVAL)

                    # Любая полученная строка (в т.ч. прогресс-бар) — активность.
                    last_activity = time.time()

                    cleaned = line.replace("\r", "").strip()
                    if not cleaned:
                        continue

                    # Ищем путь установки
                    # Deployed to 'C:\\ProgramData\\chocolatey\\lib\\vlc'
                    m_path = path_regex.search(cleaned)
                    if m_path:
                        found_path = m_path.group("path").strip().strip('"').strip("'")
                        self.last_install_path = found_path

                    if cmd and ("winget" in cmd[0].lower() or "snap" in cmd[0].lower()):
                        cleaned = re.sub(r"[█▓▒░\\|/\-]+", "", cleaned).strip()
                        if not cleaned:
                            continue

                    if any(p.search(cleaned) for p in compiled_already):
                        is_already_installed = True
                        self._emit_log(f"{prefix} [УЖЕ УСТАНОВЛЕНО]: {cleaned}", on_log)
                        continue

                    if any(p.search(cleaned) for p in compiled_errors):
                        has_custom_error = True
                        self._emit_log(f"{prefix} [ОШИБКА]: {cleaned}", on_log)
                        continue

                    m = progress_re.search(cleaned)
                    if m:
                        try:
                            percent = int(m.group(1))
                            self._emit_log(f"{prefix}: {cleaned}", on_log)
                            self._emit_progress(percent, on_progress)
                            continue
                        except ValueError:
                            pass

                    self._emit_log(f"{prefix}: {cleaned}", on_log)

                except queue.Empty:
                    if (
                        process.poll() is not None
                        and not t_reader.is_alive()
                        and output_queue.empty()
                    ):
                        break

                    now = time.time()
                    if last_activity is None:
                        # Процесс ещё не сказал ни слова — ждём стартовый грейс.
                        if now - process_started_at > self.startup_timeout:
                            logger.error(
                                "Стартовый таймаут ({}s). Убиваем {}.",
                                self.startup_timeout,
                                prefix,
                            )
                            self._emit_log(f"{prefix}: ТАЙМАУТ (нет вывода)...", on_log)
                            self._kill_process(process)
                            return RC_TIMEOUT
                    else:
                        # Вывод уже был — обычный inactivity-таймаут.
                        if now - last_activity > self.timeout:
                            logger.error(
                                "Таймаут ({}s). Убиваем {}.", self.timeout, prefix
                            )
                            self._emit_log(f"{prefix}: ТАЙМАУТ...", on_log)
                            self._kill_process(process)
                            return RC_TIMEOUT

            process.wait()
            rc = process.returncode

            if has_custom_error:
                rc = RC_CUSTOM_ERROR
            elif is_already_installed and rc in (0, None):
                rc = RC_ALREADY_INSTALLED

            return rc if rc is not None else RC_CUSTOM_ERROR

        except Exception as e:
            logger.critical(
                "Ошибка процесса {}: {}\n{}", prefix, e, traceback.format_exc()
            )
            return RC_CUSTOM_ERROR

    @staticmethod
    def _kill_process(process: subprocess.Popen) -> None:
        try:
            process.kill()
            process.wait(timeout=3)
            if process.stdout:
                process.stdout.close()
        except Exception:
            pass
