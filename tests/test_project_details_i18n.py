# -*- coding: utf-8 -*-
"""La ficha del proyecto debe hablar el idioma elegido (issue #138).

``ProjectDetailsDialog`` construía a mano el título de la ventana, la cabecera
de la lista de scripts y los valores de reserva de publisher, categoría e
insignia de app instalada. Con la interfaz en otro idioma seguían en español
(o en inglés suelto) aunque el resto del diálogo ya usaba ``tr()``.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication, QLabel  # noqa: E402

import lib.i18n as i18n  # noqa: E402
from lib.projectDetailsDialog import ProjectDetailsDialog  # noqa: E402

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
DETAILS_KEYS = (
    "manager.title_app",
    "manager.title_project",
    "manager.scripts",
    "manager.installed",
    "common.unknown",
)

#: Literales que la ficha escribía en duro y ya no deben volver.
_OLD_LITERALS = (
    "Scripts ejecutables:",
    '"Instalado"',
    "'Instalado'",
    "f\"Proyecto: ",
    "f\"App: ",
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


def _pkg(folder):
    return {
        "titulo": "Mi App",
        "name": "mi-app",
        "version": "1.0",
        "folder": str(folder),
    }


def _dialog(code, folder, is_app=False):
    assert i18n.i18n.load_translation(code)
    return ProjectDetailsDialog(None, _pkg(folder), is_app=is_app)


def _labels(dialog):
    return [label.text() for label in dialog.findChildren(QLabel)]


def _meta_text(dialog):
    texts = [text for text in _labels(dialog) if "&bull;" in text]
    assert texts, "la ficha no pintó la línea de metadatos"
    return texts[0]


@pytest.fixture(autouse=True)
def spanish_start():
    app = _ensure_app()
    i18n.i18n.initialize(app, "es")
    previous = i18n.i18n.get_current_lang()
    try:
        yield
    finally:
        i18n.i18n.load_translation(previous)


def test_project_title_and_labels_follow_the_language(tmp_path):
    dialog = _dialog("fr", tmp_path)
    try:
        catalog = _catalog("fr")
        assert dialog.titlebar.title_lbl.text() == "Projet : Mi App"
        assert any(catalog["manager.scripts"] in text for text in _labels(dialog))
        meta = _meta_text(dialog)
        assert catalog["common.unknown"] in meta
    finally:
        dialog.deleteLater()


def test_app_title_and_installed_badge_follow_the_language(tmp_path):
    dialog = _dialog("ja", tmp_path, is_app=True)
    try:
        catalog = _catalog("ja")
        assert dialog.titlebar.title_lbl.text() == "アプリ: Mi App"
        assert catalog["manager.installed"] in _meta_text(dialog)
    finally:
        dialog.deleteLater()


def test_ficha_recovers_spanish_after_english(tmp_path):
    dialog = _dialog("en", tmp_path)
    try:
        assert dialog.titlebar.title_lbl.text() == "Project: Mi App"
        assert "Scripts ejecutables:" not in _labels(dialog)
    finally:
        dialog.deleteLater()


def test_every_catalog_translates_the_project_details_keys():
    english = _catalog("en")
    offenders = {}
    for code in LANGUAGES:
        catalog = _catalog(code)
        missing = sorted(key for key in DETAILS_KEYS if key not in catalog)
        untranslated = (
            sorted(key for key in DETAILS_KEYS if catalog.get(key) == english.get(key))
            if code != "en"
            else []
        )
        no_placeholder = [
            key
            for key in ("manager.title_app", "manager.title_project")
            if "{name}" not in catalog.get(key, "")
        ]
        if missing or untranslated or no_placeholder:
            offenders[code] = {
                "missing": missing,
                "untranslated": untranslated,
                "no_placeholder": no_placeholder,
            }
    assert offenders == {}, f"claves de la ficha sin traducir: {offenders}"


def test_project_details_source_has_no_hardcoded_literals():
    source = (ROOT / "lib" / "projectDetailsDialog.py").read_text(encoding="utf-8")
    remaining = [literal for literal in _OLD_LITERALS if literal in source]
    assert remaining == [], f"literales sin traducir en projectDetailsDialog.py: {remaining}"
