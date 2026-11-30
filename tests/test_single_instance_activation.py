# -*- coding: utf-8 -*-
"""El segundo arranque trae al frente la ventana ya abierta (Q-039 B, issue #25).

La instancia única ya rechazaba el segundo proceso; en un ejecutable de Windows
sin consola el aviso por ``stderr`` no se veía, así que el usuario sólo notaba
que «no pasaba nada». Ahora el segundo arranque avisa por un canal local y la
ventana viva se restaura y se enfoca.
"""

import io
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from lib import single_instance

ROOT = Path(__file__).resolve().parents[1]

pytest.importorskip("PyQt6.QtWidgets")

_APP = None


def _ensure_app():
    global _APP
    if _APP is None:
        from PyQt6.QtWidgets import QApplication

        _APP = QApplication.instance() or QApplication([])
    return _APP


@pytest.fixture(scope="session")
def qt_app():
    return _ensure_app()


@pytest.fixture(autouse=True)
def _guard_enabled(tmp_path, monkeypatch):
    """Activa la guarda y aísla su cerrojo y su canal en una carpeta temporal."""
    monkeypatch.setenv(single_instance.DISABLE_ENV, "1")
    monkeypatch.setenv(single_instance.DIR_ENV, str(tmp_path))
    yield tmp_path


def _pump(app, seconds=3.0, until=None):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        if until is not None and until():
            return True
        time.sleep(0.01)
    return bool(until()) if until is not None else True


def test_the_channel_follows_the_lock_folder(tmp_path, monkeypatch):
    first = single_instance.activation_name()
    assert first and "/" not in first and "\\" not in first

    monkeypatch.setenv(single_instance.DIR_ENV, str(tmp_path / "otra"))
    assert single_instance.activation_name() != first


def test_the_server_calls_the_callback(qt_app):
    calls = []
    server = single_instance.start_activation_server(
        lambda: calls.append("activate")
    )
    assert server is not None
    try:
        assert single_instance.notify_running_instance() is True
        assert _pump(qt_app, until=lambda: calls)
    finally:
        server.close()


def test_notify_returns_false_without_a_server(qt_app):
    assert single_instance.notify_running_instance(timeout=0.2) is False


CHILD = """
import os, sys
sys.path.insert(0, os.environ["ROOT"])
from lib.single_instance import notify_running_instance

sys.exit(0 if notify_running_instance(name=sys.argv[1], timeout=5.0) else 3)
"""


def test_a_second_process_activates_the_first(qt_app, tmp_path):
    calls = []
    name = single_instance.activation_name()
    server = single_instance.start_activation_server(
        lambda: calls.append("activate"), name=name
    )
    assert server is not None
    env = dict(
        os.environ,
        ROOT=str(ROOT),
        PYTHONPATH=str(ROOT),
        QT_QPA_PLATFORM="offscreen",
        PM_SINGLE_INSTANCE="1",
        PM_SINGLE_INSTANCE_DIR=str(tmp_path),
    )
    child = subprocess.Popen(
        [sys.executable, "-u", "-c", CHILD, name],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        cwd=str(ROOT),
    )
    try:
        assert _pump(qt_app, 8.0, until=lambda: calls), child.stderr.read()
    finally:
        child.wait(timeout=15)
        server.close()
    assert child.returncode == 0


def test_the_window_comes_to_front(qt_app):
    import packagemaker as pm

    window = pm.PackageTodoGUI()
    try:
        window.install_activation_server()
        window.show()
        window.hide()
        assert window.isVisible() is False

        assert single_instance.notify_running_instance() is True
        assert _pump(qt_app, until=window.isVisible)
        assert window.isVisible() is True
    finally:
        server = getattr(window, "_activation_server", None)
        if server is not None:
            server.close()
        window.close()


def test_claim_or_exit_notifies_before_exiting(monkeypatch):
    calls = []
    monkeypatch.setattr(
        single_instance, "notify_running_instance", lambda *a, **k: calls.append(1) or True
    )
    monkeypatch.setattr(
        single_instance,
        "claim",
        lambda *a, **k: single_instance.InstanceLock(
            path=Path("/tmp/no-existe.lock"), acquired=False, owner_pid=4321
        ),
    )
    with pytest.raises(SystemExit) as exc:
        single_instance.claim_or_exit(stream=io.StringIO())
    assert exc.value.code == single_instance.EXIT_ALREADY_RUNNING
    assert calls
