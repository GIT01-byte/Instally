"""Главное окно Instally — PyQt6 redesign."""

from __future__ import annotations

import importlib
import sys
from typing import Optional, Any, Dict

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
    QFrame,
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QColor, QPalette

from frontend.theme import (
    APP_STYLESHEET,
    ACCENT_PRIMARY,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TEXT_MUTED,
)
from frontend.icons import (
    make_search_icon,
    make_gear_icon,
    make_refresh_icon,
    make_log_icon,
)
from frontend.widgets.app_card import AppCard
from frontend.widgets.task_queue import TaskQueue
from frontend.widgets.log_dialog import LogDialog
from frontend.widgets.elided_label import ElidedLabel
from frontend.qt_adapter import UiAdapter
from frontend.qt_task_manager import QtTaskManager


class MainWindow(QMainWindow):
    def __init__(
        self,
        catalog_data: dict,
        adapter: Optional[UiAdapter] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Instally")
        self.resize(1320, 860)
        self.setMinimumSize(920, 620)
        self.setStyleSheet(APP_STYLESHEET)

        self.catalog_data: dict = catalog_data or {}
        self.adapter = adapter or UiAdapter(self)
        self.adapter.log_updated.connect(self._on_log)
        self.adapter.progress_updated.connect(self._on_progress)

        self._columns = 0
        self._app_states: Dict[str, str] = {}
        self._app_messages: Dict[str, str] = {}
        self._cards_by_key: Dict[str, AppCard] = {}
        self._task_to_key: Dict[str, str] = {}
        self._task_names: Dict[str, str] = {}
        self._logs: list[str] = []
        self._log_dialog: Optional[LogDialog] = None
        self._active_task_id: Optional[str] = None

        self._build_ui()

        self.task_manager = QtTaskManager(self.adapter, self.queue, self)
        self.task_manager.task_started.connect(self._on_task_started)
        self.task_manager.task_finished.connect(self._on_task_finished)

        self._update_columns(force_render=True)

    # ---------- UI ----------
    def _build_ui(self) -> None:
        central = QWidget(self)
        central.setObjectName("CentralWidget")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 12)
        root.setSpacing(12)

        # Top Bar
        top = QWidget()
        top.setObjectName("TopBar")
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(12)

        logo_icon = QLabel("◆")
        logo_icon.setStyleSheet(f"color: {ACCENT_PRIMARY}; font-size: 20px;")
        top_layout.addWidget(logo_icon)

        title = QLabel("Instally")
        title.setObjectName("AppTitle")
        top_layout.addWidget(title)

        self.search = QLineEdit()
        self.search.setObjectName("SearchInput")
        self.search.setPlaceholderText("Поиск программ…")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(
            make_search_icon(16, TEXT_SECONDARY),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        pal = self.search.palette()
        pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(TEXT_MUTED))
        self.search.setPalette(pal)
        self.search.textChanged.connect(self._on_search)
        top_layout.addWidget(self.search, 1)

        self.force_check = QCheckBox("Переустановка")
        self.force_check.setToolTip("Переустановить поверх / игнорировать зависимости")
        top_layout.addWidget(self.force_check)

        self.service_btn = QPushButton()
        self.service_btn.setObjectName("IconBtn")
        self.service_btn.setIcon(make_gear_icon(18, TEXT_PRIMARY))
        self.service_btn.setIconSize(QSize(18, 18))
        self.service_btn.setToolTip("Сервисное меню")
        self.service_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.service_btn.clicked.connect(self._open_service_menu)
        top_layout.addWidget(self.service_btn)

        self.refresh_btn = QPushButton()
        self.refresh_btn.setObjectName("IconBtn")
        self.refresh_btn.setIcon(make_refresh_icon(18, TEXT_PRIMARY))
        self.refresh_btn.setIconSize(QSize(18, 18))
        self.refresh_btn.setToolTip("Обновить каталог")
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.clicked.connect(self._refresh_catalog)
        top_layout.addWidget(self.refresh_btn)

        root.addWidget(top)

        # Catalog scroll
        self.catalog_scroll = QScrollArea()
        self.catalog_scroll.setObjectName("CatalogScroll")
        self.catalog_scroll.setWidgetResizable(True)
        self.catalog_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.catalog_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.catalog_container = QWidget()
        self.catalog_container.setObjectName("CatalogContainer")
        self.catalog_layout = QVBoxLayout(self.catalog_container)
        self.catalog_layout.setContentsMargins(0, 0, 0, 0)
        self.catalog_layout.setSpacing(18)
        self.catalog_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.catalog_scroll.setWidget(self.catalog_container)
        root.addWidget(self.catalog_scroll, 1)

        # Bottom panel
        bottom = QWidget()
        bottom.setObjectName("BottomPanel")
        bottom_layout = QVBoxLayout(bottom)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.setSpacing(0)

        self.queue = TaskQueue()
        self.queue.clear_requested.connect(self._on_clear_queue)
        bottom_layout.addWidget(self.queue)

        footer = QFrame()
        footer.setObjectName("FooterBar")
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(0, 0, 0, 0)
        footer_layout.setSpacing(0)

        footer_row = QWidget()
        fr_layout = QHBoxLayout(footer_row)
        fr_layout.setContentsMargins(12, 8, 12, 6)
        fr_layout.setSpacing(8)

        self.status_label = ElidedLabel("Система готова.")
        self.status_label.setObjectName("StatusLabel")
        fr_layout.addWidget(self.status_label, 1)

        self.log_btn = QPushButton("Показать лог")
        self.log_btn.setObjectName("GhostBtn")
        self.log_btn.setIcon(make_log_icon(16, TEXT_SECONDARY))
        self.log_btn.setIconSize(QSize(16, 16))
        self.log_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.log_btn.clicked.connect(self._show_log_dialog)
        fr_layout.addWidget(self.log_btn)

        footer_layout.addWidget(footer_row)

        self.progress = QProgressBar()
        self.progress.setObjectName("GlobalProgress")
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        footer_layout.addWidget(self.progress)

        bottom_layout.addWidget(footer)
        root.addWidget(bottom, 0)

    # ---------- Адаптивная сетка ----------
    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_columns()

    def _current_columns(self) -> int:
        width = (
            self.catalog_scroll.viewport().width()
            if hasattr(self, "catalog_scroll")
            else self.width()
        )
        if width >= 1200:
            return 4
        if width >= 900:
            return 3
        return 2

    def _update_columns(self, force_render: bool = False) -> None:
        cols = self._current_columns()
        if force_render or cols != self._columns:
            self._columns = cols
            self._render_catalog(self._apply_filter())

    # ---------- Каталог ----------
    @staticmethod
    def _app_key(app: Any) -> str:
        if isinstance(app, dict):
            return str(app.get("name", ""))
        if isinstance(app, tuple) and app:
            return str(app[0])
        return str(app)

    def _apply_filter(self) -> dict:
        q = self.search.text().lower().strip() if hasattr(self, "search") else ""
        if not q:
            return self.catalog_data

        filtered: dict = {}
        for cat, apps in self.catalog_data.items():
            matched = []
            for app in apps:
                if isinstance(app, dict):
                    name = str(app.get("name", "")).lower()
                    desc = str(app.get("desc", "")).lower()
                elif isinstance(app, tuple):
                    name = str(app[0] if len(app) > 0 else "").lower()
                    desc = str(app[1] if len(app) > 1 else "").lower()
                else:
                    name, desc = str(app).lower(), ""
                if q in name or q in desc:
                    matched.append(app)
            if matched:
                filtered[cat] = matched
        return filtered

    def _on_search(self, text: str) -> None:
        self._render_catalog(self._apply_filter())

    def _render_catalog(self, data: dict) -> None:
        while self.catalog_layout.count():
            item = self.catalog_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        self._cards_by_key.clear()

        if not data:
            empty = QLabel("Ничего не найдено")
            empty.setObjectName("MutedLabel")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.catalog_layout.addWidget(empty)
            self.catalog_layout.addStretch(1)
            return

        cols = self._columns or 4

        for cat_name, apps in data.items():
            section = QWidget()
            section.setObjectName("CatalogSection")
            sec_layout = QVBoxLayout(section)
            sec_layout.setContentsMargins(0, 0, 0, 0)
            sec_layout.setSpacing(10)

            header = QHBoxLayout()
            header.setSpacing(8)
            title = QLabel(str(cat_name))
            title.setObjectName("SectionTitle")
            header.addWidget(title)

            count = QLabel(f"{len(apps)} шт.")
            count.setObjectName("SectionCount")
            header.addWidget(count)
            header.addStretch(1)
            sec_layout.addLayout(header)

            line = QFrame()
            line.setFixedHeight(1)
            line.setStyleSheet("background-color: #2E3140; border: none;")
            sec_layout.addWidget(line)

            grid_w = QWidget()
            grid_w.setObjectName("CatalogGrid")
            grid = QGridLayout(grid_w)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setHorizontalSpacing(12)
            grid.setVerticalSpacing(12)

            for idx, app in enumerate(apps):
                card = AppCard(app)
                key = self._app_key(app)
                self._cards_by_key[key] = card
                card.install_requested.connect(self._on_install)

                state = self._app_states.get(key)
                if state:
                    card.set_state(state, self._app_messages.get(key))

                r, c = divmod(idx, cols)
                grid.addWidget(card, r, c)

            for c in range(cols):
                grid.setColumnStretch(c, 1)

            sec_layout.addWidget(grid_w)
            self.catalog_layout.addWidget(section)

        self.catalog_layout.addStretch(1)

    def _refresh_catalog(self) -> None:
        """Перечитывает модули каталога с диска и обновляет UI."""
        try:
            for mod_name in (
                "data.programs_catalog",
                "data.test_catalog",
                "data.catalog",
            ):
                if mod_name in sys.modules:
                    importlib.reload(sys.modules[mod_name])

            from data.catalog_loader import parse_catalog_for_ui

            self.catalog_data = parse_catalog_for_ui()
            self._render_catalog(self._apply_filter())
            self._append_log("Каталог перечитан и обновлён.")
            self._set_status("Каталог обновлён.")
        except Exception as e:
            self._append_log(f"Ошибка обновления каталога: {e}")
            self._set_status("Не удалось обновить каталог — подробнее в логе.")

    # ---------- Установка ----------
    def _on_install(self, app_data: dict) -> None:
        key = self._app_key(app_data)
        if self._app_states.get(key) in ("queued", "installing"):
            return

        force = (
            self.force_check.isChecked()
            or bool(app_data.get("force"))
            or self._app_states.get(key) == "installed"
        )

        name = str(app_data.get("name", key))
        task_id = self.task_manager.add_task(
            app_name=name,
            package=str(app_data.get("package", "") or ""),
            winget_package=str(app_data.get("winget", "") or ""),
            snap_package=str(app_data.get("snap", "") or ""),
            is_snap_classic=bool(app_data.get("snap_classic", False)),
            download_url=app_data.get("download_url") or None,
            force=force,
        )

        self._task_to_key[task_id] = key
        self._task_names[task_id] = name
        self._active_task_id = task_id

        self._app_states[key] = "queued"
        self._app_messages[key] = "В очереди…"
        card = self._cards_by_key.get(key)
        if card:
            card.set_state("queued", "В очереди…")

        self._set_status(f"Задача добавлена в очередь: {name}")

    def _on_task_started(self, task_id: str) -> None:
        key = self._task_to_key.get(task_id)
        name = self._task_names.get(task_id, "программа")

        if key:
            self._app_states[key] = "installing"
            self._app_messages[key] = "Установка…"
            card = self._cards_by_key.get(key)
            if card:
                card.set_state("installing", "Установка…")

        self._set_status(f"Установка: {name}…")

    def _on_task_finished(self, task_id: str, status_icon: str, message: str) -> None:
        key = self._task_to_key.get(task_id)
        name = self._task_names.get(task_id, "программа")

        if key:
            if status_icon == "✅":
                state, msg = "installed", "Установлено"
            elif status_icon == "⚠️":
                state, msg = "installed", "Уже установлено"
            elif status_icon == "⏹":
                state, msg = "error", "Отменено"
            else:
                state, msg = "error", message or "Ошибка"

            self._app_states[key] = state
            self._app_messages[key] = msg
            card = self._cards_by_key.get(key)
            if card:
                card.set_state(state, msg)

            if status_icon == "✅":
                self._set_status(f"Готово: {name}")
            elif status_icon == "⚠️":
                self._set_status(f"{name}: уже установлено")
            elif status_icon == "⏹":
                self._set_status(f"{name}: отменено")
            else:
                self._set_status(f"Ошибка: {name} — подробнее в логе")

        if self._active_task_id == task_id:
            self._active_task_id = None

    def _on_clear_queue(self) -> None:
        self.task_manager.clear_all()
        self.queue.clear_all()
        self.progress.setValue(0)

        for key, st in list(self._app_states.items()):
            if st in ("queued", "installing"):
                self._app_states[key] = "default"
                self._app_messages.pop(key, None)
                card = self._cards_by_key.get(key)
                if card:
                    card.set_state("default")

        self._active_task_id = None
        self._append_log("Очередь задач очищена.")
        self._set_status("Система готова.")

    # ---------- Статус / лог / прогресс ----------
    def _set_status(self, text: str) -> None:
        self.status_label.setFullText(text)

    def _append_log(self, text: str) -> None:
        self._logs.append(text)
        if len(self._logs) > 2000:
            self._logs = self._logs[-2000:]
        if self._log_dialog is not None and self._log_dialog.isVisible():
            self._log_dialog.append_log(text)

    def _on_log(self, text: str) -> None:
        if not text:
            return
        self._append_log(text)

    def _on_progress(self, value: int) -> None:
        try:
            v = max(0, min(100, int(value)))
        except Exception:
            v = 0
        self.progress.setValue(v)

    def _show_log_dialog(self) -> None:
        if self._log_dialog is None:
            self._log_dialog = LogDialog(self)
        self._log_dialog.set_logs(self._logs)
        self._log_dialog.show()
        self._log_dialog.raise_()
        self._log_dialog.activateWindow()

    # ---------- Сервисное меню ----------
    def _open_service_menu(self) -> None:
        from frontend.widgets.service_menu import ServiceMenu

        menu = ServiceMenu(self)
        menu.test_finished.connect(self._on_service_test_finished)
        menu.exec()

    def _on_service_test_finished(self, results: dict) -> None:
        total = results.get("total", 0)
        ok = results.get("ok", 0)
        warn = results.get("warnings", 0)
        err = results.get("errors", 0)

        summary = (
            f"Тест пакетов: всего {total}, OK {ok}, fallback {warn}, ошибок {err}."
        )
        self._append_log(summary)

        if self._active_task_id is None:
            self._set_status(
                f"Проверка завершена: всего {total}, OK {ok}, ошибок {err}."
            )
