# -*- coding: utf-8 -*-
"""El updater no aborta con Qt cuando no hay pantalla (R-6f3d1a84, issue #225).

``_require_gui()`` sólo miraba si PyQt6 estaba instalado. En una máquina sin
pantalla (SSH, CI, un servidor, WSL sin X) ``QApplication`` aborta el proceso
con «could not load the Qt platform plugin "xcb"» y el código 134, sin decir que
la operación puede hacerse con ``--silent``. El guard debe reconocer esa
situación y explicarla antes de crear ninguna ventana.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

import updater  # noqa: E402

_DISPLAY_VARS = ("DISPLAY", "WAYLAND_DISPLAY", "QT_QPA_PLATFORM")


def _headless(monkeypatch):
    for name in _DISPLAY_VARS:
        monkeypatch.delenv(name, raising=False)


def test_require_gui_rejects_a_headless_session(monkeypatch, capsys):
    _headless(monkeypatch)
    monkeypatch.setattr(updater, "PYQT6_AVAILABLE", True)

    with pytest.raises(SystemExit) as excinfo:
        updater._require_gui()

    assert excinfo.value.code == 1
    stderr = capsys.readouterr().err
    assert "--silent" in stderr
    assert "pantalla" in stderr


def test_require_gui_accepts_an_x11_display(monkeypatch):
    _headless(monkeypatch)
    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.setattr(updater, "PYQT6_AVAILABLE", True)

    assert updater._require_gui() is None


def test_require_gui_accepts_wayland(monkeypatch):
    _headless(monkeypatch)
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.setattr(updater, "PYQT6_AVAILABLE", True)

    assert updater._require_gui() is None


def test_require_gui_accepts_an_offscreen_platform(monkeypatch):
    """``QT_QPA_PLATFORM`` (offscreen, minimal…) sí puede crear la ventana."""
    _headless(monkeypatch)
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setattr(updater, "PYQT6_AVAILABLE", True)

    assert updater._require_gui() is None


def test_require_gui_keeps_the_missing_pyqt6_message(monkeypatch, capsys):
    monkeypatch.setattr(updater, "PYQT6_AVAILABLE", False)

    with pytest.raises(SystemExit) as excinfo:
        updater._require_gui()

    assert excinfo.value.code == 1
    assert "PyQt6" in capsys.readouterr().err


def test_display_available_is_always_true_on_windows_and_macos(monkeypatch):
    _headless(monkeypatch)
    monkeypatch.setattr(updater.sys, "platform", "win32")
    assert updater._display_available() is True
    monkeypatch.setattr(updater.sys, "platform", "darwin")
    assert updater._display_available() is True


@pytest.mark.skipif(
    not sys.platform.startswith("linux"), reason="la detección sin pantalla es de Linux"
)
def test_updater_install_without_display_exits_with_a_message(tmp_path):
    """Reproduce el aborto: sin pantalla debe salir con 1 y mencionar --silent."""
    package = tmp_path / "demo.iflapp"
    package.write_bytes(b"PK\x05\x06" + b"\x00" * 18)
    env = {key: value for key, value in os.environ.items() if key not in _DISPLAY_VARS}
    env["PYTHONPATH"] = str(ROOT)
    result = subprocess.run(
        [sys.executable, str(ROOT / "updater.py"), "--install", str(package)],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 1, result.stderr
    assert "--silent" in result.stderr
    assert "Qt platform plugin" not in result.stderr
