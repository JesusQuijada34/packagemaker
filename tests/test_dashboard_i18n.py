# -*- coding: utf-8 -*-
"""El dashboard del IDE debe hablar el idioma elegido (issue #137).

``DashboardWindow`` mezclaba ``tr()`` con literales en español: las tarjetas,
el panel de proyectos recientes y los títulos de los selectores de carpeta
seguían en español con la interfaz en cualquiera de los otros trece idiomas.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication, QGroupBox, QLabel  # noqa: E402

import lib.i18n as i18n  # noqa: E402
import lib.pm_dashboard as dashboard  # noqa: E402

LANG_DIR = ROOT / "lang"
LANGUAGES = (
    "es",
    "en",
    "fr",
    "de",
    "it",
    "pt",
    "nl",
    "pl",
    "tr",
    "ru",
    "ja",
    "ko",
    "zh",
    "ar",
)
DASHBOARD_KEYS = (
    "dashboard.card_repo_title",
    "dashboard.card_repo_desc",
    "dashboard.card_project_title",
    "dashboard.card_project_desc",
    "dashboard.card_new_title",
    "dashboard.card_new_desc",
    "dashboard.recent_projects",
    "dashboard.pick_repo",
    "dashboard.pick_project",
)

#: Literales que el dashboard escribía en duro y ya no deben volver.
_OLD_LITERALS = (
    "Modificar repositorio",
    "Proyecto PackageMaker",
    "Crea un proyecto desde cero con plantillas optimizadas",
    "Proyectos recientes",
    "Seleccionar repositorio GitHub",
    "Seleccionar proyecto PackageMaker",
)

_APP = None


def _ensure_app():
    """Conserva una referencia a la QApplication durante la sesión de pruebas."""
    global _APP
    _APP = QApplication.instance() or QApplication([])
    return _APP


def _flatten(data, prefix=""):
    flat = {}
    for key, value in data.items():
        if key.startswith("_"):
            continue
        full = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(_flatten(value, full))
        else:
            flat[full] = value
    return flat


def _catalog(code):
    return _flatten(json.loads((LANG_DIR / f"{code}.json").read_text(encoding="utf-8")))


@pytest.fixture()
def language():
    app = _ensure_app()
    i18n.i18n.initialize(app, "es")
    previous = i18n.i18n.get_current_lang()

    def switch(code):
        assert i18n.i18n.load_translation(code)
        return dashboard.DashboardWindow(launch_editor=lambda *args: None)

    try:
        yield switch
    finally:
        i18n.i18n.load_translation(previous)


def _label_texts(window):
    return [label.text() for label in window.findChildren(QLabel)]


def test_dashboard_cards_follow_the_language(language):
    window = language("fr")
    try:
        texts = _label_texts(window)
        catalog = _catalog("fr")
        for key in (
            "dashboard.card_repo_title",
            "dashboard.card_repo_desc",
            "dashboard.card_project_title",
            "dashboard.card_new_title",
        ):
            assert catalog[key] in texts, f"{key} no llegó a la tarjeta"
        groups = [group.title() for group in window.findChildren(QGroupBox)]
        assert catalog["dashboard.recent_projects"] in groups
    finally:
        window.deleteLater()


def test_dashboard_recovers_spanish_after_english(language):
    window = language("en")
    try:
        texts = _label_texts(window)
        catalog = _catalog("en")
        assert catalog["dashboard.card_new_title"] in texts
        assert "Nuevo proyecto" not in texts
    finally:
        window.deleteLater()


def test_folder_pickers_use_the_translated_caption(language, monkeypatch):
    captions = []

    def fake_dialog(parent, caption, directory, *args, **kwargs):
        captions.append(caption)
        return ""

    monkeypatch.setattr(dashboard.QFileDialog, "getExistingDirectory", fake_dialog)
    window = language("de")
    try:
        window.open_github_repo()
        window.open_pm_project()
    finally:
        window.deleteLater()

    catalog = _catalog("de")
    assert captions == [
        catalog["dashboard.pick_repo"],
        catalog["dashboard.pick_project"],
    ]


def test_every_catalog_translates_the_dashboard_window():
    english = _catalog("en")
    offenders = {}
    for code in LANGUAGES:
        catalog = _catalog(code)
        missing = sorted(key for key in DASHBOARD_KEYS if key not in catalog)
        untranslated = (
            sorted(key for key in DASHBOARD_KEYS if catalog.get(key) == english.get(key))
            if code != "en"
            else []
        )
        if missing or untranslated:
            offenders[code] = {"missing": missing, "untranslated": untranslated}
    assert offenders == {}, f"claves del dashboard sin traducir: {offenders}"


def test_dashboard_source_has_no_hardcoded_literals():
    source = (ROOT / "lib" / "pm_dashboard.py").read_text(encoding="utf-8")
    remaining = [literal for literal in _OLD_LITERALS if literal in source]
    assert remaining == [], f"literales sin traducir en pm_dashboard.py: {remaining}"
