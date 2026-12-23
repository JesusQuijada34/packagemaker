# -*- coding: utf-8 -*-
"""Regresión: el icono de carpeta de MoonFix se ve en los dos temas.

``mf_input.addAction(get_icon("folder", 16))`` conservaba el blanco original
del SVG (``dark=None``). En tema claro el campo de ruta es blanco, así que el
icono desaparecía; es el mismo caso que el issue #47 con los iconos del
Acerca de, pero en un control que entonces no se revisó.
"""

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication  # noqa: E402

_APP = None


def _ensure_app():
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication(sys.argv)
    return _APP


@pytest.fixture(scope="module")
def qapp():
    return _ensure_app()


@pytest.fixture()
def isolated_store(tmp_path, monkeypatch):
    from lib import pm_data

    monkeypatch.setattr(pm_data, "_data_dir", lambda: tmp_path)
    store = pm_data.PMDataStore(path=tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", store)
    return store


def _opaque_colours(icon, size=16):
    image = icon.pixmap(size, size).toImage()
    colours = []
    for x in range(image.width()):
        for y in range(image.height()):
            colour = image.pixelColor(x, y)
            if colour.alpha() > 100:
                colours.append((colour.red(), colour.green(), colour.blue()))
    return colours


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_moonfix_browse_icon_is_visible(qapp, isolated_store, mode):
    import packagemaker as pm
    from lib.design_tokens import set_theme_dark, theme_is_dark

    original = theme_is_dark()
    win = pm.PackageTodoGUI()
    try:
        win.last_theme_mode = mode
        win.apply_theme()
        win._build_page("moonfix")
        colours = _opaque_colours(win.mf_browse_action.icon())
        assert colours, "el icono de carpeta no se pintó"
        # El blanco del SVG original es invisible sobre el campo de ruta.
        assert all(max(rgb) < 200 for rgb in colours), colours[:5]
    finally:
        win.close()
        qapp.processEvents()
        set_theme_dark(original)
