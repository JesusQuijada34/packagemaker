# -*- coding: utf-8 -*-
"""Regresión: la página Crear expande ``~`` en la ruta del icono.

``apply_project_icon`` ya aceptaba ``~/icono.png``, pero la página comprobaba
``os.path.exists`` sobre el texto literal y descartaba la elección, aplicando
el icono por defecto del programa. La ruta escrita a mano con ``~`` debe
acabar en ``app/app-icon.png`` del proyecto recién creado.
"""

import os
import sys
from pathlib import Path

import pytest
from PIL import Image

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


def _create_from_page(qapp, monkeypatch, tmp_path, icon_path):
    import packagemaker as pm

    projects = tmp_path / "projects"
    monkeypatch.setattr(pm, "BASE_DIR", str(projects))
    monkeypatch.setattr(
        pm.PackageTodoGUI,
        "_refresh_author_field",
        lambda self: self.input_autor.setText("JesusQuijada34"),
    )

    win = pm.PackageTodoGUI()
    try:
        win.input_empresa.setText("JesusQuijada34")
        win.input_nombre_logico.setText("demoapp")
        win.input_nombre_completo.setText("Demo App")
        win.input_version.setText("1.0")
        win.input_icon.setText(icon_path)
        win.checkbox_windows.setChecked(True)
        win.checkbox_linux.setChecked(False)
        win.on_github_verification_finished(True, "")
        qapp.processEvents()
    finally:
        win.close()
        qapp.processEvents()

    projects = sorted(path for path in projects.iterdir() if path.is_dir())
    assert len(projects) == 1, [path.name for path in projects]
    return projects[0]


def test_create_page_expands_home_in_icon_path(
    qapp, isolated_store, monkeypatch, tmp_path
):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    source = home / "elegido.png"
    Image.new("RGBA", (48, 48), (220, 20, 60, 255)).save(source, format="PNG")

    project = _create_from_page(qapp, monkeypatch, tmp_path, "~/elegido.png")

    applied = project / "app" / "app-icon.png"
    assert applied.is_file()
    with Image.open(applied) as image:
        assert image.convert("RGBA").getpixel((0, 0)) == (220, 20, 60, 255)
