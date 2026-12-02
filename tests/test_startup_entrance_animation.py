# -*- coding: utf-8 -*-
"""Issue #38: el arranque entra deslizándose suavemente desde abajo.

La animación se preparaba al final de ``PackageTodoGUI.__init__``, antes de que
la ventana y el splash estuvieran en pantalla. En un equipo lento el
deslizamiento podía agotarse antes del primer fotograma visible y, además,
animaba ``windowOpacity`` sobre una ventana translúcida, el camino que en
Windows provoca tirones. Ahora la geometría se prepara al construir y el
deslizamiento se reproduce cuando ``main`` ya mostró el splash.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtTest import QTest  # noqa: E402


def _window(monkeypatch, duration_ms=40):
    import packagemaker as pm

    monkeypatch.setattr(pm, "STARTUP_SLIDE_MS", duration_ms, raising=False)
    return pm.PackageTodoGUI()


def test_prepare_places_the_window_below_its_final_position(_qt_app):
    import packagemaker as pm

    window = pm.PackageTodoGUI()
    try:
        target = window._startup_target_pos
        assert target is not None
        assert window.y() > target.y(), "la ventana debe empezar por debajo del centro"
        assert window.windowOpacity() == 1.0, "no se anima la opacidad de la ventana"
    finally:
        window.deleteLater()


def test_start_slides_the_window_to_its_target_without_fading(_qt_app, monkeypatch):
    window = _window(monkeypatch)
    try:
        target = window._startup_target_pos
        assert target is not None
        window.start_startup_animation()
        assert window._startup_target_pos is None, "el arranque sólo se reproduce una vez"
        assert window.windowOpacity() == 1.0
        QTest.qWait(160)
        assert window.pos() == target
        assert window.windowOpacity() == 1.0
    finally:
        window.deleteLater()


def test_start_without_preparation_is_a_noop(_qt_app):
    import packagemaker as pm

    window = pm.PackageTodoGUI()
    try:
        window._startup_target_pos = None
        before = window.pos()
        window.start_startup_animation()
        QTest.qWait(30)
        assert window.pos() == before
    finally:
        window.deleteLater()


def test_main_starts_the_entrance_after_showing_the_splash():
    text = (ROOT / "packagemaker.py").read_text(encoding="utf-8")
    body = text[text.index("\ndef main("):]
    show_at = body.index("main_window.show()")
    splash_at = body.index("splash.show_splash()")
    start_at = body.index("main_window.start_startup_animation()")
    assert show_at < splash_at < start_at
    # La opacidad de la ventana translúcida no se anima al arrancar.
    assert 'animate_property(self, "windowOpacity"' not in text
