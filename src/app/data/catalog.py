"""
Главный файл каталога. Объединяет основной каталог и тестовые программы.
"""

from __future__ import annotations

from .programs_catalog import PROGRAMS_CATALOG
from .test_catalog import TEST_CATALOG

CATALOG = PROGRAMS_CATALOG + TEST_CATALOG
