# -*- coding: utf-8 -*-
"""El asistente de nuevo proyecto respeta la plataforma y la versión elegidas.

Regresión de dos fallos del asistente (``lib/pm_dashboard.py``):

* la plataforma se deducía del texto visible del desplegable, así que en
  cualquier idioma distinto del español «Cross-platform» no coincidía con
  «Multiplataforma» y el proyecto se creaba como ``Knosthalij``;
* la versión se pasaba sin normalizar, así que ``1`` o ``v2`` —válidos en el
  resto de la aplicación— abortaban con «Versión inválida».
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication  # noqa: E402

import lib.i18n as i18n  # noqa: E402
import lib.notificationSystem as notifications  # noqa: E402
import lib.pm_dashboard as dashboard  # noqa: E402

_APP = None


def _ensure_app():
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication(sys.argv)
    return _APP


@pytest.fixture()
def qt_app():
    app = _ensure_app()
    i18n.i18n.initialize(app, "es")
    return app


@pytest.fixture()
def use_language(qt_app):
    previous = i18n.i18n.get_current_lang()

    def switch(lang):
        assert i18n.i18n.load_translation(lang)
        return dashboard.NewProjectWizard()

    yield switch
    i18n.i18n.load_translation(previous)


@pytest.fixture()
def notifications_spy(monkeypatch):
    calls = []
    monkeypatch.setattr(
        notifications, "error", lambda title, message, **kw: calls.append(("error", message))
    )
    monkeypatch.setattr(
        notifications, "warning", lambda title, message, **kw: calls.append(("warning", message))
    )
    return calls


def _fill(wizard, location, *, version="1.0.0", platform_index=0):
    wizard.input_publisher.setText("Acme")
    wizard.input_app.setText("app")
    wizard.input_name.setText("Nombre")
    wizard.input_version.setText(version)
    wizard.input_platform.setCurrentIndex(platform_index)
    wizard.input_location.setText(str(location))


def _details(project_path):
    return ET.parse(Path(project_path) / "details.xml").getroot()


@pytest.mark.parametrize("lang", ["es", "en", "fr", "de"])
def test_platform_choices_carry_canonical_ids_in_every_language(use_language, lang):
    wizard = use_language(lang)
    expected = ["Knosthalij", "Danenone", "AlphaCube"]
    assert [wizard.input_platform.itemData(i) for i in range(3)] == expected
    assert [wizard.input_platform.itemText(i) for i in range(3)] == [
        i18n.tr("dashboard.platform_windows"),
        i18n.tr("dashboard.platform_linux"),
        i18n.tr("dashboard.platform_multi"),
    ]


def test_cross_platform_creates_an_alphacube_project(
    use_language, notifications_spy, tmp_path
):
    wizard = use_language("en")
    _fill(wizard, tmp_path, platform_index=2)
    wizard.create_project()

    assert notifications_spy == []
    assert wizard.project_path is not None
    project_path = Path(wizard.project_path)
    assert project_path.name.endswith("-AlphaCube")
    details = _details(project_path)
    assert details.findtext("platform") == "AlphaCube"
    assert details.findtext("publisher") == "Acme"
    assert details.findtext("app") == "app"


def test_windows_and_linux_choices_keep_their_platforms(
    use_language, notifications_spy, tmp_path
):
    for index, expected in ((0, "Knosthalij"), (1, "Danenone")):
        wizard = use_language("fr")
        target = tmp_path / expected
        target.mkdir()
        _fill(wizard, target, platform_index=index)
        wizard.create_project()
        assert wizard.project_path is not None, notifications_spy
        assert Path(wizard.project_path).name.endswith(f"-{expected}")
        assert _details(wizard.project_path).findtext("platform") == expected


def test_short_version_is_normalized(use_language, notifications_spy, tmp_path):
    wizard = use_language("es")
    _fill(wizard, tmp_path, version="2")
    wizard.create_project()

    assert notifications_spy == []
    assert wizard.project_path is not None
    project_path = Path(wizard.project_path)
    assert ".v2.0-" in project_path.name
    assert _details(project_path).findtext("version").startswith("v2.0-")


def test_unparseable_version_falls_back_to_the_default(
    use_language, notifications_spy, tmp_path
):
    """Mismo criterio que el resto de la aplicación: sin números, ``1.0``."""
    wizard = use_language("es")
    _fill(wizard, tmp_path, version="no-es-version")
    wizard.create_project()

    assert notifications_spy == []
    assert wizard.project_path is not None
    assert ".v1.0-" in Path(wizard.project_path).name


def test_location_expands_the_home_directory(
    use_language, notifications_spy, tmp_path, monkeypatch
):
    """``~/Proyectos`` debe crear el proyecto en el home, no en una carpeta ``~``."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.chdir(tmp_path)

    wizard = use_language("es")
    _fill(wizard, "~/Proyectos")
    wizard.create_project()

    assert notifications_spy == []
    assert wizard.project_path is not None
    project_path = Path(wizard.project_path)
    assert project_path.parent == home / "Proyectos"
    assert project_path.is_dir()
    assert not (Path.cwd() / "~").exists()

