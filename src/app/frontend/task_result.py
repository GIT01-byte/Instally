"""Чистая логика определения результата задачи без зависимости от Qt."""

from __future__ import annotations

def _classify_result(
    cancel: bool, timed_out: bool, failed: bool, already: bool, force: bool
) -> tuple[str, str, str]:
    """Классифицировать итог установки без зависимости от QApplication."""
    if cancel:
        return ("cancelled", "⏹", "Отменено")
    if timed_out:
        return ("timeout", "❌", "Таймаут установки")
    if failed:
        return ("failed", "❌", "Ошибка установки")
    if already and not force:
        return ("already_installed", "⚠️", "Уже установлено")
    return ("success", "✅", "Готово")

