"""QtTaskManager — очередь задач для PyQt6 (UI-агностичный бэкенд)."""

from __future__ import annotations

import sys
import threading
import queue
import uuid
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal

from service.installer import install
from engines.zipEngine import download_and_extract_zip
from frontend.qt_adapter import UiAdapter
from frontend.widgets.task_queue import TaskQueue


class Task:
    def __init__(
        self,
        app_name: str,
        package: str,
        winget_package: str,
        snap_package: str,
        is_snap_classic: bool,
        download_url: Optional[str],
        force: bool,
    ) -> None:
        self.id = uuid.uuid4().hex[:8]
        self.app_name = app_name
        self.package = package
        self.winget_package = winget_package
        self.snap_package = snap_package
        self.is_snap_classic = is_snap_classic
        self.download_url = download_url
        self.force = force
        self.cancel_event = threading.Event()


class QtTaskManager(QObject):
    task_started = pyqtSignal(str)
    task_finished = pyqtSignal(str, str, str)

    def __init__(self, adapter: UiAdapter, task_queue: TaskQueue, parent=None) -> None:
        super().__init__(parent)
        self.adapter = adapter
        self.task_queue = task_queue
        self._queue: queue.Queue[Task] = queue.Queue()
        self._current_task: Optional[Task] = None
        self._stop_event = threading.Event()

        self.task_queue.cancel_requested.connect(self._on_cancel_requested)

        threading.Thread(
            target=self._process_queue, daemon=True, name="QtTaskManager"
        ).start()

    def add_task(
        self,
        app_name: str,
        package: str,
        winget_package: str = "",
        snap_package: str = "",
        is_snap_classic: bool = False,
        download_url: Optional[str] = None,
        force: bool = False,
    ) -> str:
        task = Task(
            app_name=app_name,
            package=package,
            winget_package=winget_package,
            snap_package=snap_package,
            is_snap_classic=is_snap_classic,
            download_url=download_url,
            force=force,
        )
        self._queue.put(task)
        self.task_queue.add_task(task.id, f"⏸ {task.app_name} — В очереди...")
        return task.id

    def _on_cancel_requested(self, task_id: str) -> None:
        if self._current_task and self._current_task.id == task_id:
            self._current_task.cancel_event.set()
            self.task_queue.update_task(
                task_id,
                f"⏹ {self._current_task.app_name} — Отмена...",
                hide_cancel=True,
            )
            return

        for task in list(self._queue.queue):
            if task.id == task_id:
                task.cancel_event.set()
                self.task_queue.update_task(
                    task_id, f"⏹ {task.app_name} — Отменено", hide_cancel=True
                )
                break

    def clear_all(self) -> None:
        if self._current_task:
            self._current_task.cancel_event.set()

        while True:
            try:
                task = self._queue.get_nowait()
            except queue.Empty:
                break
            task.cancel_event.set()
            self._queue.task_done()

    def _process_queue(self) -> None:
        while not self._stop_event.is_set():
            try:
                task: Task = self._queue.get(timeout=1.0)
            except queue.Empty:
                continue

            self._current_task = task

            if task.cancel_event.is_set():
                self.task_queue.update_task(
                    task.id, f"⏹ {task.app_name} — Отменено", hide_cancel=True
                )
                self._current_task = None
                self._queue.task_done()
                continue

            self.task_started.emit(task.id)
            self.task_queue.update_task(task.id, f"⚙️ {task.app_name} — Установка...")

            try:
                if task.download_url:
                    thread = download_and_extract_zip(
                        url=task.download_url,
                        app_name=task.app_name,
                        on_log=self.adapter.set_log,
                        on_progress=self.adapter.set_progress,
                        cancel_event=task.cancel_event,
                    )
                else:
                    snap_map = {}
                    if task.snap_package:
                        snap_map[task.package] = (
                            task.snap_package,
                            task.is_snap_classic,
                        )
                    winget_mapping = (
                        {task.package: task.winget_package}
                        if task.winget_package
                        else {}
                    )
                    args = ["-y"]
                    if task.force:
                        if sys.platform == "win32":
                            args.append("--force")
                        elif sys.platform.startswith("linux"):
                            args.append("--reinstall")

                    thread = install(
                        action="install",
                        on_log=self.adapter.set_log,
                        on_progress=self.adapter.set_progress,
                        packages=[task.package],
                        args=args,
                        winget_mapping=winget_mapping,
                        snap_mapping=snap_map,
                        cancel_event=task.cancel_event,
                    )

                if thread:
                    thread.join()

                failed = getattr(thread, "failed_packages", []) if thread else []
                already = getattr(thread, "already_installed", []) if thread else []
                install_path = getattr(thread, "install_path", "") if thread else ""
                timed_out = getattr(thread, "timed_out", False) if thread else False

                if task.cancel_event.is_set():
                    self.task_queue.update_task(
                        task.id,
                        f"⏹ {task.app_name} — Отменено",
                        path=install_path,
                        hide_cancel=True,
                    )
                    self.task_finished.emit(task.id, "⏹", "Отменено")
                elif timed_out:
                    self.task_queue.update_task(
                        task.id,
                        f"❌ {task.app_name} — Таймаут",
                        path=install_path,
                        hide_cancel=True,
                    )
                    self.task_finished.emit(task.id, "❌", "Таймаут установки")
                elif failed:
                    self.task_queue.update_task(
                        task.id,
                        f"❌ {task.app_name} — Ошибка",
                        path=install_path,
                        hide_cancel=True,
                    )
                    self.task_finished.emit(task.id, "❌", "Ошибка установки")
                elif already and not task.force:
                    self.task_queue.update_task(
                        task.id,
                        f"⚠️ {task.app_name} — Уже установлено",
                        path=install_path,
                        hide_cancel=True,
                    )
                    self.task_finished.emit(task.id, "⚠️", "Уже установлено")
                else:
                    self.task_queue.update_task(
                        task.id,
                        f"✅ {task.app_name} — Готово",
                        path=install_path,
                        hide_cancel=True,
                    )
                    self.task_finished.emit(task.id, "✅", "Готово")

            except Exception as e:
                self.adapter.set_log(f"[TaskManager] Ошибка: {e}")
                self.task_queue.update_task(
                    task.id, f"❌ {task.app_name} — Ошибка", hide_cancel=True
                )
                self.task_finished.emit(task.id, "❌", str(e))
            finally:
                self._current_task = None
                self._queue.task_done()

    def stop(self) -> None:
        self._stop_event.set()
        if self._current_task:
            self._current_task.cancel_event.set()
