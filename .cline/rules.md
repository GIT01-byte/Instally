# Project rules for Instally / SISADMIN_PROGRAMM

## Stack

- Python 3.12+, PyQt6
- Package manager: Poetry
- Tests: pytest (если есть)
- Lint/format: ruff / flake8 / black (если настроены)

## Architecture

- UI (frontend/) не импортирует engines/ напрямую
- Engines UI-agnostic, общаются через on_log / on_progress
- Data layer не зависит от UI

## Workflow

- Работать в feature-ветке, не в main
- Сначала анализ/план, потом правки
- После изменений запускать линтер/тесты, если они есть
- Не менять существующие интерфейсы без предупреждения

## Safety

- Не коммитить секреты/ключи
- Не удалять файлы без подтверждения
- Не переписывать миграции/схемы данных без предупреждения

## Style

- Type hints на публичных функциях
- Docstrings в Google style
- Минимальные, читаемые функции; без «магических» чисел
