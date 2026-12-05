# -*- coding: utf-8 -*-
"""Issue #47: los iconos del Acerca de deben verse en el tema claro."""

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


def _opaque_colours(icon, size=18):
    image = icon.pixmap(size, size).toImage()
    colours = []
    for x in range(image.width()):
        for y in range(image.height()):
            colour = image.pixelColor(x, y)
            if colour.alpha() > 100:
                colours.append((colour.red(), colour.green(), colour.blue()))
    return colours


def test_about_social_icons_are_visible_in_light_mode(qapp, isolated_store):
    import packagemaker as pm
    from lib.design_tokens import set_theme_dark, theme_is_dark

    original = theme_is_dark()
    win = pm.PackageTodoGUI()
    try:
        win.last_theme_mode = "light"
        win.apply_theme()
        win.page_about
        for name in ("about_github_btn", "about_telegram_btn"):
            colours = _opaque_colours(getattr(win, name).icon())
            assert colours, name
            assert all(max(rgb) < 200 for rgb in colours), (name, colours[:5])
    finally:
        win.close()
        qapp.processEvents()
        set_theme_dark(original)


def test_about_page_has_a_scrollable_content_area(qapp, isolated_store):
    import packagemaker as pm

    win = pm.PackageTodoGUI()
    try:
        win.page_about
        assert hasattr(win, "about_scroll")
        assert win.about_scroll.widget() is not None
        assert win.about_scroll.verticalScrollBarPolicy() != 0
    finally:
        win.close()
        qapp.processEvents()
