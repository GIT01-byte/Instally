"""Сервисное меню: диагностика окружения + проверка каталога программ + проверка обновлений (frameless-модалка)."""

from __future__ import annotations

import os
import platform
import socket
import sys
import threading
import importlib
from pathlib import Path
from typing import Optional, List, Tuple

from PyQt6.QtWidgets import (
    QDialog,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QProgressBar,
)
from PyQt6.QtCore import Qt, pyqtSignal, QPoint, QUrl
from PyQt6.QtGui import QShortcut, QKeySequence, QDesktopServices

from frontend.theme import (
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    TEXT_MUTED,
    STATUS_SUCCESS,
    STATUS_ERROR,
    STATUS_INFO,
)
from frontend.icons import make_close_icon
from frontend.widgets.activity_rings import ActivityRings
from service.update_checker import get_current_version, check_for_updates


class _CheckRow(QWidget):
    def __init__(self, title: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("CheckRow")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.dot = QLabel("○")
        self.dot.setFixedWidth(14)
        self.dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.dot)

        self.title = QLabel(title)
        self.title.setObjectName("CheckTitle")
        layout.addWidget(self.title, 1)

        self.detail = QLabel("")
        self.detail.setObjectName("CheckDetail")
        self.detail.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self.detail)

        self.set_status("waiting")

    def set_status(self, status: str, detail: str = "") -> None:
        if status == "waiting":
            self.dot.setText("○")
            self.dot.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 13px;")
        elif status == "checking":
            self.dot.setText("◐")
            self.dot.setStyleSheet(f"color: {STATUS_INFO}; font-size: 13px;")
        elif status == "ok":
            self.dot.setText("●")
            self.dot.setStyleSheet(f"color: {STATUS_SUCCESS}; font-size: 13px;")
        else:
            self.dot.setText("●")
            self.dot.setStyleSheet(f"color: {STATUS_ERROR}; font-size: 13px;")
        self.detail.setText(detail)


class _DraggableHeader(QWidget):
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("ModalHeader")
        self._drag_pos: Optional[QPoint] = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = (
                event.globalPosition().toPoint()
                - self.window().frameGeometry().topLeft()
            )
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self.window().move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None
        super().mouseReleaseEvent(event)


def _import_run_tests():
    here = Path(__file__).resolve()
    candidates = [
        here.parents[2],
        here.parents[3],
        here.parents[4],
    ]
    for c in candidates:
        if str(c) not in sys.path:
            sys.path.insert(0, str(c))

    module_names = [
        "tests.test_programm_founds",
        "app.tests.test_programm_founds",
        "src.tests.test_programm_founds",
    ]
    for name in module_names:
        try:
            mod = importlib.import_module(name)
            if hasattr(mod, "run_tests"):
                return mod.run_tests
        except Exception:
            continue
    raise ImportError("Не найден tests.test_programm_founds.run_tests")


class ServiceMenu(QDialog):
    test_finished = pyqtSignal(dict)
    diagnostics_updated = pyqtSignal(list)
    catalog_progress = pyqtSignal(int, int, str)
    catalog_item_done = pyqtSignal(str, str, str)
    update_checked = pyqtSignal(dict)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("ServiceMenuDialog")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setModal(True)
        self.setFixedWidth(540)

        self._centered = False
        self._check_rows: dict[str, _CheckRow] = {}
        self._live_ok = 0
        self._live_warn = 0
        self._live_err = 0
        self._live_total = 0
        self._update_asset_url = ""
        self._update_html_url = ""

        self.diagnostics_updated.connect(self._on_diagnostics_updated)
        self.test_finished.connect(self._on_test_finished_internal)
        self.catalog_progress.connect(self._on_catalog_progress)
        self.catalog_item_done.connect(self._on_catalog_item_done)
        self.update_checked.connect(self._on_update_checked)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.modal_frame = QFrame()
        self.modal_frame.setObjectName("ServiceModal")
        outer.addWidget(self.modal_frame)

        root = QVBoxLayout(self.modal_frame)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = _DraggableHeader()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 12, 12, 12)
        header_layout.setSpacing(8)

        title = QLabel("Сервисное меню")
        title.setObjectName("ModalTitle")
        header_layout.addWidget(title)
        header_layout.addStretch(1)

        close_btn = QPushButton()
        close_btn.setObjectName("IconBtn")
        close_btn.setIcon(make_close_icon(14, TEXT_SECONDARY))
        close_btn.setToolTip("Закрыть")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.reject)
        header_layout.addWidget(close_btn)

        root.addWidget(header)

        content = QWidget()
        content.setObjectName("ModalContent")
        cl = QVBoxLayout(content)
        cl.setContentsMargins(18, 16, 18, 16)
        cl.setSpacing(14)

        subtitle = QLabel(
            "Диагностика окружения, проверка доступности программ из каталога и обновления."
        )
        subtitle.setObjectName("MutedLabel")
        subtitle.setWordWrap(True)
        cl.addWidget(subtitle)

        # Блок 1: окружение
        diag_card = QFrame()
        diag_card.setObjectName("DiagCard")
        dl = QVBoxLayout(diag_card)
        dl.setContentsMargins(14, 12, 14, 12)
        dl.setSpacing(10)

        checks = [
            ("admin", "Права администратора"),
            ("pm", "Пакетный менеджер"),
            ("net", "Доступ к сети"),
            ("catalog", "Программ в каталоге"),
        ]
        for key, label in checks:
            row = _CheckRow(label)
            self._check_rows[key] = row
            dl.addWidget(row)

        cl.addWidget(diag_card)

        # Блок 2: версия и обновления
        upd_label = QLabel("Версия и обновления")
        upd_label.setObjectName("SectionTitle")
        cl.addWidget(upd_label)

        upd_card = QFrame()
        upd_card.setObjectName("DiagCard")
        ucl = QVBoxLayout(upd_card)
        ucl.setContentsMargins(14, 12, 14, 12)
        ucl.setSpacing(8)

        self.current_version_label = QLabel(f"Текущая версия: {get_current_version()}")
        self.current_version_label.setObjectName("CheckTitle")
        ucl.addWidget(self.current_version_label)

        self.update_status_label = QLabel(
            "Нажмите «Проверить обновления» для запроса к GitHub Releases."
        )
        self.update_status_label.setObjectName("CheckDetail")
        self.update_status_label.setWordWrap(True)
        ucl.addWidget(self.update_status_label)

        upd_btns = QHBoxLayout()
        upd_btns.setSpacing(8)

        self.update_check_btn = QPushButton("Проверить обновления")
        self.update_check_btn.setObjectName("SecondaryBtn")
        self.update_check_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_check_btn.clicked.connect(self._check_updates)
        upd_btns.addWidget(self.update_check_btn)

        self.update_download_btn = QPushButton("Скачать обновление")
        self.update_download_btn.setObjectName("PrimaryBtn")
        self.update_download_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_download_btn.setVisible(False)
        self.update_download_btn.clicked.connect(self._open_update_url)
        upd_btns.addWidget(self.update_download_btn)

        upd_btns.addStretch(1)
        ucl.addLayout(upd_btns)

        cl.addWidget(upd_card)

        # Блок 3: проверка каталога программ
        cat_label = QLabel("Проверка каталога программ")
        cat_label.setObjectName("SectionTitle")
        cl.addWidget(cat_label)

        cat_card = QFrame()
        cat_card.setObjectName("DiagCard")
        ccl = QVBoxLayout(cat_card)
        ccl.setContentsMargins(14, 12, 14, 12)
        ccl.setSpacing(8)

        self.catalog_step_label = QLabel(
            "Ожидание запуска — нажмите «Запустить тест программ»."
        )
        self.catalog_step_label.setObjectName("CheckTitle")
        self.catalog_step_label.setWordWrap(True)
        ccl.addWidget(self.catalog_step_label)

        self.catalog_stats_label = QLabel("✅ OK: 0   ⚠️ Fallback: 0   ❌ Ошибки: 0")
        self.catalog_stats_label.setObjectName("CheckDetail")
        self.catalog_stats_label.setWordWrap(True)
        ccl.addWidget(self.catalog_stats_label)

        cl.addWidget(cat_card)

        # Индетерминированный прогресс-бар (оставляем как было)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        self.progress.setVisible(False)
        cl.addWidget(self.progress)

        self.result_label = QLabel(
            "Нажмите «Запустить тест программ» для проверки каталога."
        )
        self.result_label.setObjectName("MutedLabel")
        self.result_label.setWordWrap(True)
        cl.addWidget(self.result_label)

        self.rings = ActivityRings(width=200, height=200)
        self.rings.setVisible(False)
        cl.addWidget(self.rings, alignment=Qt.AlignmentFlag.AlignCenter)

        self.test_btn = QPushButton("Запустить тест программ")
        self.test_btn.setObjectName("PrimaryBtn")
        self.test_btn.setMinimumHeight(40)
        self.test_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.test_btn.clicked.connect(self._run_test)
        cl.addWidget(self.test_btn)

        footer = QHBoxLayout()
        footer.addStretch(1)
        self.close_btn = QPushButton("Закрыть")
        self.close_btn.setObjectName("SecondaryBtn")
        self.close_btn.setMinimumHeight(36)
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.clicked.connect(self.accept)
        footer.addWidget(self.close_btn)
        cl.addLayout(footer)

        root.addWidget(content)

        self._esc_shortcut = QShortcut(QKeySequence("Esc"), self)
        self._esc_shortcut.activated.connect(self.reject)

        self.adjustSize()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._centered and self.parent() is not None:
            self._centered = True
            parent = self.parent().window()
            geo = self.frameGeometry()
            geo.moveCenter(parent.frameGeometry().center())
            self.move(geo.topLeft())

    def _set_all_checks(self, status: str, detail: str = "") -> None:
        for row in self._check_rows.values():
            row.set_status(status, detail)

    # ---------- Обновления ----------
    def _check_updates(self) -> None:
        self.update_check_btn.setEnabled(False)
        self.update_check_btn.setText("Проверка...")
        self.update_status_label.setText("Запрос к GitHub Releases API…")
        self.update_download_btn.setVisible(False)
        self._update_asset_url = ""
        self._update_html_url = ""

        threading.Thread(
            target=self._update_thread, daemon=True, name="UpdateCheckThread"
        ).start()

    def _update_thread(self) -> None:
        try:
            result = check_for_updates()
        except Exception as e:
            result = {"status": "error", "error": str(e)}
        self.update_checked.emit(result)

    def _on_update_checked(self, result: dict) -> None:
        self.update_check_btn.setEnabled(True)
        self.update_check_btn.setText("Проверить обновления")

        if result.get("status") != "ok":
            self.update_status_label.setText(
                f"Не удалось проверить обновления: "
                f"{result.get('error') or 'неизвестная ошибка'}"
            )
            self.update_download_btn.setVisible(False)
            self.adjustSize()
            return

        current = result.get("current", get_current_version())
        latest = result.get("latest", current)
        self._update_asset_url = result.get("asset_url", "") or ""
        self._update_html_url = result.get("html_url", "") or ""

        if result.get("is_newer"):
            published = result.get("published_at", "")
            extra = f" (опубликовано {published})" if published else ""
            self.update_status_label.setText(
                f"Доступна новая версия {latest}{extra}. Текущая: {current}."
            )
            self.update_download_btn.setVisible(
                bool(self._update_asset_url or self._update_html_url)
            )
            self.adjustSize()
        else:
            self.update_status_label.setText(f"У вас последняя версия: {current}.")
            self.update_download_btn.setVisible(False)
            self.adjustSize()

    def _open_update_url(self) -> None:
        url = self._update_asset_url or self._update_html_url
        if not url:
            return
        QDesktopServices.openUrl(QUrl(url))

    # ---------- Проверка каталога / окружения ----------
    def _run_test(self) -> None:
        self.test_btn.setEnabled(False)
        self.test_btn.setText("Проверка...")
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)

        self._live_ok = 0
        self._live_warn = 0
        self._live_err = 0
        self._live_total = 0

        self.catalog_step_label.setText("Проверка каталога программ: подготовка…")
        self.catalog_stats_label.setText("✅ OK: 0   ⚠️ Fallback: 0   ❌ Ошибки: 0")

        self.result_label.setText("Выполняется проверка окружения и каталога…")
        self.rings.setVisible(False)
        self._set_all_checks("checking", "Проверка…")

        threading.Thread(
            target=self._test_thread, daemon=True, name="ServiceTestThread"
        ).start()

    def _test_thread(self) -> None:
        checks: List[Tuple[str, str, str]] = []
        checks.append(("admin", *self._check_admin()))
        checks.append(("pm", *self._check_pm()))
        checks.append(("net", *self._check_net()))
        checks.append(("catalog", *self._check_catalog()))
        self.diagnostics_updated.emit(checks)

        def progress_cb(current: int, total: int, name: str) -> None:
            self.catalog_progress.emit(current, total, name)

        def item_cb(name: str, status: str, detail: str) -> None:
            self.catalog_item_done.emit(name, status, detail)

        try:
            run_tests = _import_run_tests()
            results = run_tests(progress_cb=progress_cb, item_cb=item_cb)
        except Exception as e:
            results = {
                "total": 0,
                "ok": 0,
                "warnings": 0,
                "errors": 0,
                "error_message": str(e),
            }
        self.test_finished.emit(results)

    def _on_catalog_progress(self, current: int, total: int, name: str) -> None:
        self._live_total = total
        if total > 0 and current > 0:
            self.catalog_step_label.setText(
                f"Проверка каталога программ: {current} из {total} — {name}"
            )
        elif total > 0:
            self.catalog_step_label.setText(
                f"Проверка каталога программ: подготовка ({total} шт.)…"
            )
        else:
            self.catalog_step_label.setText(name or "Подготовка…")

        self.result_label.setText(f"Проверяется каталог: {current} / {total} — {name}")

    def _on_catalog_item_done(self, name: str, status: str, detail: str) -> None:
        if status == "ok":
            self._live_ok += 1
        elif status == "warning":
            self._live_warn += 1
        else:
            self._live_err += 1

        self.catalog_stats_label.setText(
            f"✅ OK: {self._live_ok}   ⚠️ Fallback: {self._live_warn}   ❌ Ошибки: {self._live_err}"
        )

    def _check_admin(self) -> Tuple[str, str]:
        if platform.system().lower() == "windows":
            try:
                import ctypes

                ok = bool(ctypes.windll.shell32.IsUserAnAdmin())
                return ("ok", "Да") if ok else ("error", "Нет прав")
            except Exception:
                return ("error", "Не удалось проверить")
        try:
            ok = os.geteuid() == 0
            return ("ok", "root") if ok else ("error", "Не root")
        except Exception:
            return ("error", "Не удалось проверить")

    def _check_pm(self) -> Tuple[str, str]:
        try:
            from service.installer import _detect_engine

            eng = _detect_engine()
            names = {
                "choco": "Chocolatey",
                "apt": "APT",
                "dnf": "DNF",
                "snap": "Snap",
                "winget": "WinGet",
            }
            if eng in names:
                return ("ok", names[eng])
            return ("error", "Не определён")
        except Exception as e:
            return ("error", f"Ошибка: {e}")

    def _check_net(self) -> Tuple[str, str]:
        try:
            socket.create_connection(("1.1.1.1", 53), timeout=2.5).close()
            return ("ok", "Доступно")
        except Exception:
            return ("error", "Нет соединения")

    def _check_catalog(self) -> Tuple[str, str]:
        """Считает только те программы, которые доступны для текущей ОС."""
        try:
            from data.catalog import CATALOG

            if sys.platform == "win32":
                keys = ("choco", "winget", "download_url")
            else:
                keys = ("apt", "dnf", "snap", "download_url")

            count = 0
            for item in CATALOG:
                if any(str(item.get(k, "") or "").strip() for k in keys):
                    count += 1
            return ("ok", f"{count} программ") if count > 0 else ("error", "Пусто")
        except Exception as e:
            return ("error", f"Ошибка: {e}")

    def _on_diagnostics_updated(self, checks: list) -> None:
        for key, status, detail in checks:
            row = self._check_rows.get(key)
            if row:
                row.set_status(status, detail)

    def _on_test_finished_internal(self, results: dict) -> None:
        self.test_btn.setEnabled(True)
        self.test_btn.setText("Запустить тест программ")
        self.progress.setVisible(False)

        total = int(results.get("total", 0) or 0)
        ok = int(results.get("ok", 0) or 0)
        warn = int(results.get("warnings", 0) or 0)
        err = int(results.get("errors", 0) or 0)

        if results.get("error_message"):
            self.catalog_step_label.setText("Проверка каталога не выполнена")
            self.result_label.setText(
                f"Не удалось выполнить тест пакетов: {results['error_message']}"
            )
            self.rings.setVisible(False)
            self.adjustSize()
            return

        if total > 0:
            self.catalog_step_label.setText(
                f"Проверка каталога завершена: {total} из {total}"
            )
            self.catalog_stats_label.setText(
                f"✅ OK: {ok}   ⚠️ Fallback: {warn}   ❌ Ошибки: {err}"
            )
            self.rings.draw(ok, warn, err, "Пакеты")
            self.rings.setVisible(True)
            self.result_label.setText(
                f"Итог: всего {total}, OK {ok}, fallback {warn}, ошибок {err}."
            )
            self.adjustSize()
        else:
            self.catalog_step_label.setText("Тест не вернул данных")
            self.rings.setVisible(False)
            self.result_label.setText("Тест не вернул данных о пакетах.")
            self.adjustSize()
