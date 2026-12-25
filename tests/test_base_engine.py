from __future__ import annotations

import io
import threading

import pytest

from engines.baseEngine import (
    InstallEngine,
    RC_ALREADY_INSTALLED,
    RC_CANCELLED,
    RC_CUSTOM_ERROR,
    RC_TIMEOUT,
)


class FakeProcess:
    def __init__(self, returncode: int = 0, output: str = "") -> None:
        self.returncode = returncode
        self.stdout = io.StringIO(output)
        self.killed = False

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        return self.returncode

    def kill(self):
        self.killed = True
        self.returncode = -9


@pytest.mark.parametrize("output,patterns,expected", [
    ("", None, 0),
    ("fatal package error", [r"fatal package error"], RC_CUSTOM_ERROR),
    ("already installed", None, RC_ALREADY_INSTALLED),
])
def test_run_process_result_codes(monkeypatch, output, patterns, expected):
    process = FakeProcess(output=output)
    monkeypatch.setattr("engines.baseEngine.subprocess.Popen", lambda *a, **k: process)
    engine = InstallEngine()
    kwargs = {"error_patterns": patterns} if patterns else {
        "already_installed_patterns": [r"already installed"]
    } if expected == RC_ALREADY_INSTALLED else {}
    assert engine.run_process(["fake"], **kwargs) == expected


def test_run_process_cancelled(monkeypatch):
    process = FakeProcess()
    monkeypatch.setattr("engines.baseEngine.subprocess.Popen", lambda *a, **k: process)
    event = threading.Event()
    event.set()
    assert InstallEngine().run_process(["fake"], cancel_event=event) == RC_CANCELLED
    assert process.killed


def test_run_process_startup_timeout(monkeypatch):
    process = FakeProcess(returncode=None, output="")
    monkeypatch.setattr("engines.baseEngine.subprocess.Popen", lambda *a, **k: process)
    result = InstallEngine(timeout=0.01, startup_timeout=0.01).run_process(["fake"])
    assert result == RC_TIMEOUT


def test_install_path_is_parsed(monkeypatch):
    process = FakeProcess(output="Installing to: /opt/example/app\n")
    monkeypatch.setattr("engines.baseEngine.subprocess.Popen", lambda *a, **k: process)
    engine = InstallEngine()
    assert engine.run_process(["fake"]) == 0
    assert engine.last_install_path == "/opt/example/app"
