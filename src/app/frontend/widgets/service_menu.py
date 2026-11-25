"""Сервисное меню с визуализацией тестов (ActivityRings)."""

from __future__ import annotations

import threading
from typing import Optional, Dict, Any

from PyQt6.QtWidgets import QDialog, QVBoxLayout, QPushButton, QLabel, QWidget
from PyQt6.QtCore import Qt, pyqtSignal

from frontend.styles import BG_PANEL, FG_TITLE, FG_MUTED, FG_TEXT, ACCENT
from frontend.widgets.activity_rings import ActivityRings


class ServiceMenu(QDialog):
    """Сервисное меню с тестом пакетов и кольцами."""

    # Сигнал передаёт словарь (результат run_tests) в главный поток Qt
    test_finished = pyqtSignal(dict)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Сервисное меню")
        self.setFixedSize(500, 600)
        self.setStyleSheet(f"background-color: {BG_PANEL}; color: {FG_TEXT};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        title = QLabel("Сервисное меню")
        title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {FG_TITLE};")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        self.test_btn = QPushButton("Запустить тест программ")
        self.test_btn.setStyleSheet(
            f"background-color: {ACCENT}; color: {BG_PANEL}; "
            "padding: 10px; border-radius: 6px; font-weight: bold;"
        )
        self.test_btn.clicked.connect(self._run_test)
        layout.addWidget(self.test_btn)

        self.rings = ActivityRings(width=300, height=300, bg=BG_PANEL)
        layout.addWidget(self.rings, alignment=Qt.AlignmentFlag.AlignCenter)

        self.status_label = QLabel("Нажмите кнопку для проверки")
        self.status_label.setStyleSheet(f"color: {FG_MUTED};")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        self.close_btn = QPushButton("Закрыть")
        self.close_btn.setStyleSheet(
            f"background-color: {FG_MUTED}; color: {BG_PANEL}; "
            "padding: 8px; border-radius: 6px;"
        )
        self.close_btn.clicked.connect(self.accept)
        layout.addWidget(self.close_btn)

        # Подключаем сигнал
        self.test_finished.connect(self._update_ui)

    def _run_test(self) -> None:
        self.test_btn.setEnabled(False)
        self.test_btn.setText("Тестирование...")
        self.status_label.setText("Проверяем пакеты, подождите...")
        threading.Thread(target=self._test_thread, daemon=True).start()

    def _test_thread(self) -> None:
        """Фоновый поток: запускает тест и отправляет словарь в UI."""
        try:
            from tests.test_programm_founds import run_tests

            # run_tests печатает в консоль и возвращает dict
            results = run_tests()
        except Exception as e:
            print(f"Ошибка теста: {e}")
            results = {
                "total": 0,
                "ok": 0,
                "warnings": 0,
                "errors": 0,
                "ok_list": [],
                "warn_list": [],
                "error_list": [],
            }

        # Отправляем результат в главный поток Qt
        self.test_finished.emit(results)

    def _update_ui(self, results: Dict[str, Any]) -> None:
        """Слот, который выполняется в главном потоке Qt."""
        self.test_btn.setEnabled(True)
        self.test_btn.setText("Запустить тест программ")

        total = results.get("total", 0)
        ok = results.get("ok", 0)
        warn = results.get("warnings", 0)
        err = results.get("errors", 0)

        if total == 0:
            self.status_label.setText("Тест не нашёл программ или произошла ошибка.")
            return

        self.rings.draw(ok, warn, err)
        self.status_label.setText(
            f"Всего: {total} | OK: {ok} | Fallback: {warn} | Ошибки: {err}"
        )
