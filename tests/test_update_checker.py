from __future__ import annotations

import json
import urllib.error

from service import update_checker as checker


def test_parse_version():
    assert checker._parse_version("v1.2.3-beta") == (1, 2, 3)


def test_select_asset_by_platform(monkeypatch):
    assets = [
        {"name": "Instally-setup.exe"},
        {"name": "Instally-linux-x86_64.tar.gz"},
        {"name": "Instally-linux-aarch64.tar.gz"},
        {"name": "Instally-macos.zip"},
    ]
    monkeypatch.setattr(checker.sys, "platform", "win32")
    assert checker._select_asset(assets)["name"].endswith(".exe")
    monkeypatch.setattr(checker.sys, "platform", "linux")
    monkeypatch.setattr(checker.platform, "machine", lambda: "x86_64")
    assert "x86_64" in checker._select_asset(assets)["name"]
    monkeypatch.setattr(checker.platform, "machine", lambda: "aarch64")
    assert "aarch64" in checker._select_asset(assets)["name"]
    monkeypatch.setattr(checker.sys, "platform", "darwin")
    assert checker._select_asset(assets)["name"].endswith(".zip")


def test_check_for_updates_http_errors(monkeypatch):
    for code, expected in ((404, "Релизы"), (403, "лимит")):
        def fail(*args, _code=code, **kwargs):
            raise urllib.error.HTTPError("url", _code, "reason", {}, None)
        monkeypatch.setattr(checker.urllib.request, "urlopen", fail)
        result = checker.check_for_updates()
        assert result["status"] == "error"
        assert expected in result["error"]


def test_check_for_updates_timeout(monkeypatch):
    monkeypatch.setattr(checker.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(TimeoutError("late")))
    result = checker.check_for_updates()
    assert result["status"] == "error"
    assert "Таймаут" in result["error"]


def test_check_for_updates_success(monkeypatch):
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): return None
        def read(self):
            return json.dumps({"tag_name": "v1.0.0", "assets": []}).encode()
    monkeypatch.setattr(checker.urllib.request, "urlopen", lambda *a, **k: Response())
    result = checker.check_for_updates()
    assert result["status"] == "ok"
