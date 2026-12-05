# -*- coding: utf-8 -*-
"""Issue #84: el Acerca de debe desplazarse y no comprimir sus etiquetas."""

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication, QLabel, QScrollArea  # noqa: E402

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


@pytest.fixture()
def window(qapp, isolated_store):
    import packagemaker as pm

    win = pm.PackageTodoGUI()
    about = win.page_about
    about.resize(1000, 500)
    about.show()
    qapp.processEvents()
    try:
        yield win
    finally:
        win.close()
        qapp.processEvents()


def _label(page, text):
    for label in page.findChildren(QLabel):
        if label.text() == text:
            return label
    raise AssertionError(f"no se encontró la etiqueta {text!r}")


def test_about_content_lives_in_a_scroll_area(window):
    page = window.page_about
    scroll = page.findChild(QScrollArea)
    assert scroll is not None
    assert scroll.widget() is not None
    assert window.about_scroll is scroll


def test_about_body_scrolls_instead_of_clipping(window):
    page = window.page_about
    scroll = window.about_scroll
    body = scroll.widget()
    # Con la ventana baja el cuerpo es más alto que el viewport y se desplaza;
    # antes el layout lo comprimía hasta dejar las etiquetas en 4 px.
    assert body.height() >= body.minimumSizeHint().height()
    assert scroll.verticalScrollBar().maximum() > 0
    assert page.height() >= 400


def test_engine_spec_keeps_its_line_height(window):
    label = _label(window.page_about, "BlindCube v2.1")
    assert label.height() >= label.fontMetrics().height()


def test_action_bar_is_not_inside_the_scroll_body(window):
    scroll_body = window.about_scroll.widget()
    assert window.about_bar_title is not None
    assert not scroll_body.isAncestorOf(window.about_bar_title)
