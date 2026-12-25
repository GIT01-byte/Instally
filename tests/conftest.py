"""Общая конфигурация тестов Instally."""
from __future__ import annotations

import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "src" / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))
APP_TESTS = APP_ROOT / "tests"
if str(APP_TESTS) not in sys.path:
    sys.path.insert(0, str(APP_TESTS))
