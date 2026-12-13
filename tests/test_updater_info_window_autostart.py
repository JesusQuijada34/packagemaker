# -*- coding: utf-8 -*-
"""Construir la ventana del updater no debe lanzar la actualización (R-8f1c4a72).

``UpdaterInfoWindow`` definía ``update()`` para el botón «Actualizar», lo que
sombrea ``QWidget.update()`` (repintar). ``WipeWindow.apply()`` termina con
``widget.update()``, así que construir la ventana ejecutaba la comprobación
remota y abría un diálogo antes de que el usuario pulsara nada; si había una
versión nueva llegaba a iniciar la instalación.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets", reason="PyQt6 no instalado")

from PyQt6.QtWidgets import QApplication  # noqa: E402

_APP = None

DETAILS = {
    "app": "demo",
    "name": "demo",
    "publisher": "Influent",
    "version": "v1.0-26.11-10.05",
    "author": "JesusQuijada34",
    "platform": "Danenone",
}


def _app() -> QApplication:
    global _APP
    _APP = QApplication.instance() or QApplication([])
    return _APP


class _RepaintingWipeWindow:
    """Reproduce el final real de ``WipeWindow.apply()``: ``widget.update()``."""

    @classmethod
    def create(cls):
        return cls()

    def set_mode(self, *args, **kwargs):
        return self

    def set_radius(self, *args, **kwargs):
        return self

    def apply(self, widget):
        widget.update()
        return self


def _build(monkeypatch):
    """Construye la ventana con espías en la comprobación remota y los avisos."""
    import updater

    _app()
    remote_calls = []
    messages = []
    monkeypatch.setattr(updater, "WipeWindow", _RepaintingWipeWindow)
    monkeypatch.setattr(updater, "_rXml", lambda path: dict(DETAILS))
    monkeypatch.setattr(
        updater,
        "_rXml_r",
        lambda *args, **kwargs: remote_calls.append(args) or DETAILS["version"],
    )
    monkeypatch.setattr(
        updater.UpdaterInfoWindow,
        "show_message",
        lambda self, mode, title, msg: messages.append((mode, title, msg)),
    )
    window = updater.UpdaterInfoWindow()
    return window, remote_calls, messages


def test_building_the_window_does_not_run_an_update(monkeypatch):
    window, remote_calls, messages = _build(monkeypatch)
    try:
        assert remote_calls == []
        assert messages == []
    finally:
        window.close()
        window.deleteLater()


def test_the_window_does_not_override_qwidget_update():
    import updater

    assert "update" not in updater.UpdaterInfoWindow.__dict__
    assert hasattr(updater.UpdaterInfoWindow, "start_update")


def test_update_button_still_checks_the_remote_version(monkeypatch):
    window, remote_calls, messages = _build(monkeypatch)
    try:
        window.btn_update.click()
        assert len(remote_calls) == 1
        assert messages and messages[0][0] == "success"
        assert DETAILS["version"] in messages[0][2]
    finally:
        window.close()
        window.deleteLater()
