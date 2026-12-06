# -*- coding: utf-8 -*-
"""Regresión: la página Crear conserva la capitalización del publisher.

La ley de nombres exige que el publisher conserve la capitalización declarada
(``JesusQuijada34``), pero ``on_github_verification_finished`` lo pasaba a
minúsculas antes de construir la carpeta. El proyecto quedaba como
``jesusquijada34.demoapp...`` y ``details.xml`` perdía el dato original.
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


def _create_from_page(qapp, monkeypatch, tmp_path, publisher, app_id="demoapp"):
    import packagemaker as pm

    projects = tmp_path / "projects"
    monkeypatch.setattr(pm, "BASE_DIR", str(projects))
    # El autor sale de la sesión de GitHub; aquí se fija sin tocar el perfil.
    monkeypatch.setattr(
        pm.PackageTodoGUI,
        "_refresh_author_field",
        lambda self: self.input_autor.setText("JesusQuijada34"),
    )

    win = pm.PackageTodoGUI()
    try:
        win.input_empresa.setText(publisher)
        win.input_nombre_logico.setText(app_id)
        win.input_nombre_completo.setText("Demo App")
        win.input_version.setText("1.0")
        win.input_icon.setText("")
        win.checkbox_windows.setChecked(True)
        win.checkbox_linux.setChecked(False)
        win.on_github_verification_finished(True, "")
        qapp.processEvents()
    finally:
        win.close()
        qapp.processEvents()

    return sorted(path for path in projects.iterdir() if path.is_dir())


def _created_project(projects):
    assert len(projects) == 1, [path.name for path in projects]
    return projects[0]


def test_create_page_preserves_publisher_capitalization(
    qapp, isolated_store, monkeypatch, tmp_path
):
    project = _created_project(
        _create_from_page(qapp, monkeypatch, tmp_path, "JesusQuijada34")
    )

    assert project.name.startswith("JesusQuijada34.demoapp.")
    root = ET.parse(project / "details.xml").getroot()
    assert root.findtext("publisher") == "JesusQuijada34"


def test_create_page_transliterates_accents_without_lowercasing(
    qapp, isolated_store, monkeypatch, tmp_path
):
    project = _created_project(
        _create_from_page(qapp, monkeypatch, tmp_path, "Jesús")
    )

    assert project.name.startswith("Jesus.demoapp.")
    root = ET.parse(project / "details.xml").getroot()
    assert root.findtext("publisher") == "Jesus"
