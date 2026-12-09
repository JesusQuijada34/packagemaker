# -*- coding: utf-8 -*-
"""Las capturas del README deben mostrar páginas reales (R-1e6b4c92).

Desde que las páginas se construyen bajo demanda (R-6d1e4a83), el script de
capturas movía el índice del stack sin construir la página y las capturas 2–5
salían en blanco. Además, un cambio de página hecho por código dejaba resaltado
el ítem del sidebar de la página anterior.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication  # noqa: E402

import lib.i18n as i18n  # noqa: E402
from lib import addons_engine, pm_data  # noqa: E402
from scripts.capture_screenshots import PAGES, capture  # noqa: E402

_APP = None


def _ensure_app():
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


def test_switch_page_selects_the_matching_sidebar_item(window):
    index = window._addon_index["build"]

    window.switch_page(index)

    assert window.btn_build.isChecked()
    assert not window.btn_create.isChecked()

    window.switch_page(window._addon_index["about"])

    assert window.btn_about.isChecked()
    assert not window.btn_build.isChecked()


def test_capture_builds_every_documented_page(qt_app, isolated_store, tmp_path, monkeypatch):
    built = []
    original = addons_engine.Addon.build

    def recording(addon, host):
        built.append(addon.id)
        return original(addon, host)

    monkeypatch.setattr(addons_engine.Addon, "build", recording)

    written = capture(output_dir=tmp_path / "shots")

    assert [path.name for path in written] == [f"gui-{n}.png" for n in range(1, len(PAGES) + 1)]
    assert all(path.is_file() for path in written)
    assert built == list(PAGES), "cada captura debe construir su página, no un hueco"
