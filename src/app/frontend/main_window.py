"""Главное окно PyQt6 для Instally."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QCheckBox,
    QScrollArea,
    QGridLayout,
    QProgressBar,
    QPushButton,
)
from PyQt6.QtCore import Qt

from frontend.styles import (
    APP_STYLESHEET,
    MAX_CATALOG_COLUMNS,
    FG_TITLE,
    FG_MUTED,
    FG_TEXT,
    ACCENT,
    FG_DIM,
)
from frontend.widgets.app_card import AppCard
from frontend.widgets.task_queue import TaskQueue
from frontend.qt_adapter import UiAdapter
from frontend.qt_task_manager import QtTaskManager


class MainWindow(QMainWindow):
    def __init__(
        self, catalog_data: dict, adapter: Optional[UiAdapter] = None, parent=None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Instally — PyQt6 Edition")
        self.resize(1280, 850)
        self.setStyleSheet(APP_STYLESHEET)

        self.catalog_data = catalog_data
        self.adapter = adapter or UiAdapter(self)
        self.adapter.log_updated.connect(self._on_log)
        self.adapter.progress_updated.connect(self._on_progress)

        self._build_ui()

        # Создаём менеджер после того, как queue уже существует
        self.task_manager = QtTaskManager(self.adapter, self.queue, self)

        self._render_catalog(self.catalog_data)

    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Верхняя панель
        top = QHBoxLayout()
        logo = QLabel("◆ Instally")
        logo.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {ACCENT};")
        top.addWidget(logo)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск...")
        self.search.textChanged.connect(self._on_search)
        top.addWidget(self.search, 1)

        self.force_check = QCheckBox("Принудительно")
        top.addWidget(self.force_check)

        self.service_btn = QPushButton("⚙")
        self.service_btn.setFixedSize(32, 28)
        self.service_btn.setStyleSheet("font-size: 14px;")
        self.service_btn.clicked.connect(self._open_service_menu)
        top.addWidget(self.service_btn)

        layout.addLayout(top)

        # Каталог
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.catalog_widget = QWidget()
        self.catalog_layout = QGridLayout(self.catalog_widget)
        self.catalog_layout.setSpacing(12)
        self.scroll.setWidget(self.catalog_widget)
        layout.addWidget(self.scroll, 1)

        # Нижняя панель
        bottom = QVBoxLayout()
        queue_label = QLabel("ОЧЕРЕДЬ ЗАДАЧ")
        queue_label.setStyleSheet(
            f"color: {FG_MUTED}; font-weight: bold; font-size: 11px;"
        )
        bottom.addWidget(queue_label)

        self.queue = TaskQueue()
        bottom.addWidget(self.queue)

        self.status = QLabel("Система готова.")
        self.status.setStyleSheet(f"color: {FG_TEXT};")
        bottom.addWidget(self.status)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        bottom.addWidget(self.progress)

        layout.addLayout(bottom)

    def _render_catalog(self, data: dict) -> None:
        while self.catalog_layout.count():
            item = self.catalog_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        row, col = 0, 0
        for category, apps in data.items():
            for app in apps:
                card = AppCard(app)
                card.install_requested.connect(self._on_install)
                self.catalog_layout.addWidget(card, row, col)
                col += 1
                if col >= MAX_CATALOG_COLUMNS:
                    col = 0
                    row += 1

    def _on_search(self, text: str) -> None:
        q = text.lower().strip()
        if not q:
            self._render_catalog(self.catalog_data)
            return

        filtered: dict = {}
        for cat, apps in self.catalog_data.items():
            matched = []
            for app in apps:
                # app — кортеж: (name, desc, pkg, winget, snap, snap_classic, download_url)
                name = app[0] if len(app) > 0 else ""
                desc = app[1] if len(app) > 1 else ""
                if q in str(name).lower() or q in str(desc).lower():
                    matched.append(app)
            if matched:
                filtered[cat] = matched
        self._render_catalog(filtered)

    def _on_install(self, app_data: dict) -> None:
        self.task_manager.add_task(
            app_name=app_data["name"],
            package=app_data.get("package", ""),
            winget_package=app_data.get("winget", ""),
            snap_package=app_data.get("snap", ""),
            is_snap_classic=app_data.get("snap_classic", False),
            download_url=app_data.get("download_url"),
            force=self.force_check.isChecked(),
        )

    def _on_log(self, text: str) -> None:
        self.status.setText(text)

    def _on_progress(self, value: int) -> None:
        self.progress.setValue(value)

    def _open_service_menu(self) -> None:
        from frontend.widgets.service_menu import ServiceMenu

        menu = ServiceMenu(self)
        menu.test_finished.connect(self._on_test_finished)
        menu.exec()

    def _on_test_finished(self, results: dict) -> None:
        total = results.get("total", 0)
        ok = results.get("ok", 0)
        warn = results.get("warnings", 0)
        err = results.get("errors", 0)
        self.status.setText(
            f"Тест: всего {total}, OK {ok}, Fallback {warn}, ошибок {err}."
        )
