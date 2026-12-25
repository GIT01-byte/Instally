from __future__ import annotations

import threading
from types import SimpleNamespace

from service import installer


def finished_thread(**attrs):
    thread = threading.Thread(target=lambda: None)
    for key, value in {"failed_packages": [], "already_installed": [],
                       "install_path": "", "timed_out": False, **attrs}.items():
        setattr(thread, key, value)
    thread.start()
    return thread


def test_unknown_os_returns_dummy_with_failed_packages(monkeypatch):
    monkeypatch.setattr(installer, "_detect_engine", lambda: "unknown")
    thread = installer.install("install", packages=["x"])
    thread.join(timeout=2)
    assert thread.failed_packages == ["x"]


def test_dnf_dispatch(monkeypatch):
    monkeypatch.setattr(installer, "_detect_engine", lambda: "dnf")
    from engines import dnfEngine
    captured = {}
    monkeypatch.setattr(dnfEngine, "dnf_install", lambda **kw: captured.update(kw) or "thread")
    assert installer.install("install", packages=["x"]) == "thread"
    assert captured["packages"] == ["x"]


def test_choco_fallback_preserves_last_engine_metadata(monkeypatch):
    monkeypatch.setattr(installer, "_detect_engine", lambda: "choco")
    from engines import chocoEngine, wingetEngine
    monkeypatch.setattr(chocoEngine, "choco_install", lambda **kw: finished_thread(
        failed_packages=["pkg"], already_installed=["old"],
        install_path="/from-choco", timed_out=True))
    monkeypatch.setattr(wingetEngine, "winget_install", lambda **kw: finished_thread(
        failed_packages=[], install_path="/from-winget", timed_out=False))
    thread = installer.install("install", packages=["pkg"])
    thread.join(timeout=2)
    assert thread.failed_packages == []
    assert thread.already_installed == ["old"]
    assert thread.install_path == "/from-winget"
    assert thread.timed_out is False


def test_apt_fallback_to_snap_propagates_metadata(monkeypatch):
    monkeypatch.setattr(installer, "_detect_engine", lambda: "apt")
    from engines import aptEngine, snapEngine
    monkeypatch.setattr(aptEngine, "apt_install", lambda **kw: finished_thread(
        failed_packages=["apt-name"], already_installed=["existing"],
        install_path="/from-apt", timed_out=True))
    snap_calls = {}
    def fake_snap(**kw):
        snap_calls.update(kw)
        return finished_thread(failed_packages=[], install_path="/from-snap")
    monkeypatch.setattr(snapEngine, "snap_install", fake_snap)
    thread = installer.install(
        "install", packages=["apt-name"],
        snap_mapping={"apt-name": ("snap-name", True)},
    )
    thread.join(timeout=2)
    assert snap_calls["packages"] == [("snap-name", True)]
    assert thread.failed_packages == []
    assert thread.already_installed == ["existing"]
    assert thread.install_path == "/from-snap"
    assert thread.timed_out is False
