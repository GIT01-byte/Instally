from __future__ import annotations

from types import SimpleNamespace

from engines import chocoEngine as choco


def test_find_choco_in_path(monkeypatch):
    monkeypatch.setattr(choco.shutil, "which", lambda _: "C:/choco.exe")
    monkeypatch.setattr(choco, "_is_valid_choco", lambda _: True)
    assert choco.find_choco() == "C:/choco.exe"


def test_find_choco_standard_path(monkeypatch):
    monkeypatch.setattr(choco.shutil, "which", lambda _: None)
    monkeypatch.setattr(choco.Path, "is_file", lambda self: True)
    monkeypatch.setattr(choco, "_is_valid_choco", lambda _: True)
    assert choco.find_choco() == choco.CHOCO_DEFAULT_PATH


def test_ensure_choco_returns_none_off_windows(monkeypatch):
    monkeypatch.setattr(choco, "_CHOCO_EXE_CACHE", None)
    monkeypatch.setattr(choco, "find_choco", lambda: None)
    monkeypatch.setattr(choco.os, "name", "posix")
    assert choco.ensure_choco() is None


def test_ensure_choco_returns_none_without_admin(monkeypatch):
    monkeypatch.setattr(choco, "_CHOCO_EXE_CACHE", None)
    monkeypatch.setattr(choco, "find_choco", lambda: None)
    monkeypatch.setattr(choco.os, "name", "nt")
    monkeypatch.setattr(choco, "_is_admin_windows", lambda: False)
    assert choco.ensure_choco() is None


def test_choco_worker_marks_packages_failed_when_unavailable(monkeypatch):
    monkeypatch.setattr(choco, "ensure_choco", lambda: None)
    thread = choco.choco_install("install", packages=["demo"])
    thread.join(timeout=2)
    assert thread.failed_packages == ["demo"]
    assert thread.timed_out is False


def test_choco_install_builds_command_and_records_rc(monkeypatch):
    captured = {}

    class Engine:
        last_install_path = "/opt/demo"
        def __init__(self, **kwargs): pass
        def run_process(self, **kwargs):
            captured.update(kwargs)
            return 0

    monkeypatch.setattr(choco, "ensure_choco", lambda: "choco.exe")
    monkeypatch.setattr(choco, "InstallEngine", Engine)
    thread = choco.choco_install("install", packages=["demo"])
    thread.join(timeout=2)
    assert captured["cmd"] == ["choco.exe", "install", "demo", "-y"]
    assert thread.install_path == "/opt/demo"
    assert thread.failed_packages == []
