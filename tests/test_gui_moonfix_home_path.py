# -*- coding: utf-8 -*-
"""Regresión: MoonFix de la GUI expande ``~`` en la carpeta elegida.

La TUI ya expandía ``~`` (R-4a8c2e17), pero la página MoonFix comprobaba
``os.path.exists`` sobre el texto literal. Una ruta ``~/proyectos`` mostraba
«ruta no encontrada» aunque la carpeta existiera.
"""

import os
import sys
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


def test_moonfix_expands_home_before_checking_the_path(
    qapp, isolated_store, monkeypatch, tmp_path
):
    import packagemaker as pm
    from lib.i18n import tr

    home = tmp_path / "home"
    project = home / "moonfix-project"
    project.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))

    messages = []
    monkeypatch.setattr(
        pm.LeviathanDialog,
        "launch",
        staticmethod(lambda parent, title, message, **kwargs: messages.append(message)),
    )
    monkeypatch.setattr(
        pm.PackageTodoGUI, "check_project_issues", lambda self, path: []
    )

    win = pm.PackageTodoGUI()
    try:
        win._build_page("moonfix")
        win.mf_input.setText("~/moonfix-project")
        win.mf_batch_mode.setChecked(False)
        win.mf_start_scan()
        qapp.processEvents()
    finally:
        win.close()
        qapp.processEvents()

    assert tr("moonfix.path_missing") not in messages
    assert tr("moonfix.optimized") in messages
