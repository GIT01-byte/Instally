from __future__ import annotations

import test_programm_founds as checks


def test_run_tests_counts_and_callbacks(monkeypatch):
    monkeypatch.setattr(checks, "get_os", lambda: "windows")
    monkeypatch.setattr(checks, "CATALOG", [
        {"name": "ok", "choco": "ok"},
        {"name": "fallback", "choco": "fallback", "winget": "fallback"},
        {"name": "missing", "choco": "missing"},
        {"name": "direct", "download_url": "https://example.invalid/a.exe"},
    ])
    monkeypatch.setattr(checks, "_check_choco", lambda pkg: pkg == "ok")
    monkeypatch.setattr(checks, "_check_winget", lambda pkg: pkg == "fallback")
    progress, items = [], []
    result = checks.run_tests(lambda *args: progress.append(args), lambda *args: items.append(args))
    assert (result["total"], result["ok"], result["warnings"], result["errors"]) == (4, 2, 1, 1)
    assert progress and len(items) == 4


def test_check_result_cache(monkeypatch):
    checks.clear_check_cache()
    calls = []
    monkeypatch.setattr(checks, "_check_choco", lambda pkg: calls.append(pkg) or True)
    assert checks._cached_check(checks._check_choco, "sample")
    assert checks._cached_check(checks._check_choco, "sample")
    assert calls == ["sample"]
    checks.clear_check_cache()


def test_run_tests_linux_apt_and_snap_checks(monkeypatch):
    monkeypatch.setattr(checks, "get_os", lambda: "linux")
    monkeypatch.setattr(checks, "CATALOG", [
        {"name": "apt-ok", "apt": "apt-ok"},
        {"name": "snap-only", "apt": "apt-miss", "snap": "snap-ok"},
    ])
    monkeypatch.setattr(checks, "_check_apt", lambda pkg: pkg == "apt-ok")
    monkeypatch.setattr(checks, "_check_dnf", lambda pkg: False)
    monkeypatch.setattr(checks, "_check_snap", lambda pkg: pkg == "snap-ok")
    checks.clear_check_cache()
    result = checks.run_tests()
    assert result["ok"] == 1
    assert result["warnings"] == 1
    assert result["errors"] == 0
