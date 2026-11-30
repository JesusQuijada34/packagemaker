# -*- coding: utf-8 -*-
"""Arranque con páginas diferidas (R-6d1e4a83, issue #29).

En un equipo de 2 núcleos construir las nueve páginas costaba 4,69 s de los
14,76 s de arranque. Ahora sólo se crea la primera y el resto ocupa un hueco en
el stack hasta que se abre. Estas pruebas fijan el contrato: el arranque no
construye páginas de más y abrirlas conserva el orden y la descripción.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication, QLabel, QWidget  # noqa: E402

import lib.i18n as i18n  # noqa: E402
from lib import addons_engine, pm_data  # noqa: E402

_APP = None


def _ensure_app():
    """Qt aborta el proceso si la QApplication se recolecta a mitad de test."""
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication(sys.argv)
    return _APP


@pytest.fixture(scope="session")
def qt_app():
    app = _ensure_app()
    i18n.i18n.initialize(app, "es")
    return app


@pytest.fixture()
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setattr(pm_data, "_data_dir", lambda: tmp_path)
    store = pm_data.PMDataStore(path=tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", store)
    return store


@pytest.fixture()
def window(qt_app, isolated_store):
    import packagemaker as pm

    win = pm.PackageTodoGUI()
    yield win
    win.close()
    qt_app.processEvents()


def test_startup_builds_only_the_first_page(qt_app, isolated_store, monkeypatch):
    import packagemaker as pm

    built = []
    original = addons_engine.Addon.build

    def counting(addon, host):
        built.append(addon.id)
        return original(addon, host)

    monkeypatch.setattr(addons_engine.Addon, "build", counting)
    win = pm.PackageTodoGUI()
    try:
        ids = [addon.id for addon in win._addons]
        assert built == ids[:1], "el arranque sólo debe construir la primera página"
        assert win.stack.count() == len(ids)
        assert win.stack.currentWidget() is win.page_create
        for addon_id in ids[1:]:
            assert f"page_{addon_id}" not in win.__dict__
            placeholder = win.stack.widget(ids.index(addon_id))
            assert isinstance(placeholder, QWidget)
            assert placeholder.objectName() == f"PagePlaceholder_{addon_id}"
    finally:
        win.close()
        qt_app.processEvents()


def test_switch_page_builds_the_page_in_its_slot(window):
    index = window._addon_index["config"]
    placeholder = window.stack.widget(index)

    window.switch_page(index)

    page = window.page_config
    assert window.stack.widget(index) is page
    assert window.stack.currentWidget() is page
    assert window.stack.count() == len(window._addons)
    assert placeholder.objectName() == "PagePlaceholder_config"
    assert window.stack.indexOf(placeholder) == -1


def test_attribute_access_builds_the_page(window):
    page = window.page_report

    assert type(page).__name__ == "ReportPage"
    assert window.report_page is page
    assert window.stack.widget(window._addon_index["report"]) is page


def test_lazy_page_keeps_its_description(window):
    window.switch_page(window._addon_index["help"])

    bar = window.page_help._pm_action_bar
    assert bar.subtitle_label.text().strip()


def test_apply_ui_language_does_not_build_deferred_pages(window):
    deferred = [
        addon.id
        for addon in window._addons
        if f"page_{addon.id}" not in window.__dict__
    ]
    assert deferred, "el arranque debe dejar páginas sin construir"

    window.apply_ui_language()

    for addon_id in deferred:
        assert f"page_{addon_id}" not in window.__dict__


def test_lazy_page_is_born_in_the_active_language(qt_app, isolated_store):
    import lib.i18n as i18n_module
    import packagemaker as pm

    def texts(win):
        return [label.text() for label in win.page_help.findChildren(QLabel)]

    try:
        i18n_module.i18n.load_translation("en")
        win = pm.PackageTodoGUI()
        try:
            win.switch_page(win._addon_index["help"])
            english = texts(win)
            assert "Ayuda" not in english
            assert "Help" in english
        finally:
            win.close()
            qt_app.processEvents()
    finally:
        i18n_module.i18n.load_translation("es")
