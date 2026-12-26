"""Offline unit tests for installer orchestration."""
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_ROOT))

from engines.baseEngine import (
    RC_ALREADY_INSTALLED,
    RC_CANCELLED,
    RC_CUSTOM_ERROR,
    RC_TIMEOUT,
)
from service import installer


def test_return_codes_are_distinct():
    assert len({RC_CANCELLED, RC_ALREADY_INSTALLED, RC_TIMEOUT, RC_CUSTOM_ERROR}) == 4


def test_detect_engine_windows(monkeypatch):
    monkeypatch.setattr(installer.platform, "system", lambda: "Windows")
    assert installer._detect_engine() == "choco"


def test_detect_engine_unknown_without_supported_package_manager(monkeypatch):
    monkeypatch.setattr(installer.platform, "system", lambda: "FreeBSD")
    assert installer._detect_engine() == "unknown"


def test_unsupported_engine_reports_failed_packages(monkeypatch):
    monkeypatch.setattr(installer, "_detect_engine", lambda: "unknown")
    thread = installer.install("install", packages=["sample-package"])
    thread.join(timeout=2)
    assert not thread.is_alive()
    assert thread.failed_packages == ["sample-package"]
    assert thread.timed_out is False
