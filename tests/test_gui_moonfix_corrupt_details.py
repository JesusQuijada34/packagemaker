# -*- coding: utf-8 -*-
"""R-2f8c6d14: el MoonFix de la GUI también reconstruye un ``details.xml`` ilegible.

Con el archivo truncado el asistente dejaba la identidad vacía y reparaba con
los valores por defecto (``publisher="influent"``, ``app`` = nombre completo de
la carpeta y plataforma Windows). La carpeta canónica declara los tres datos y
es la fuente que usa el CLI cuando el archivo no se puede leer.
"""

import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def qapp():
    qt = pytest.importorskip("PyQt6.QtWidgets")
    app = qt.QApplication.instance() or qt.QApplication([])
    yield app
    app.processEvents()


@pytest.fixture
def isolated_store(tmp_path, monkeypatch):
    from lib import pm_data

    monkeypatch.setattr(pm_data, "_data_dir", lambda: tmp_path)
    store = pm_data.PMDataStore(path=tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", store)
    return store


class _Widget:
    def setValue(self, value):
        pass

    def append(self, text):
        pass

    def setEnabled(self, value):
        pass


def test_gui_moonfix_rebuilds_corrupt_details_from_the_folder(
    qapp, isolated_store, monkeypatch, tmp_path
):
    import packagemaker as pm
    from lib.makeselfEngine.templates import create_project_from_templates

    project = tmp_path / "Acme.demo.v1.0-26.12-16.00-AlphaCube"
    create_project_from_templates(
        project,
        "Acme",
        "demo",
        "Demo",
        "Tester",
        "AlphaCube",
        version_base="1.0",
        timestamp="26.12-16.00",
    )
    (project / "details.xml").write_text(
        "<app><publisher>Acme</publisher><app>demo", encoding="utf-8"
    )

    messages = []
    monkeypatch.setattr(
        pm.LeviathanDialog,
        "launch",
        staticmethod(lambda *args, **kwargs: messages.append(args)),
    )

    win = pm.PackageTodoGUI()
    try:
        win._ejecutarMoonFix(
            str(project), True, True, True, True, _Widget(), _Widget(), _Widget(), _Widget()
        )
    finally:
        win.close()
        qapp.processEvents()

    root = ET.parse(project / "details.xml").getroot()
    assert root.findtext("publisher") == "Acme"
    assert root.findtext("app") == "demo"
    assert root.findtext("platform") == "AlphaCube"
    assert root.findtext("version") == "v1.0-26.12-16.00"
    assert messages, "el asistente debe informar del resultado"
