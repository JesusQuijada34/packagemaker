# -*- coding: utf-8 -*-
"""La cabecera del explorador del editor debe seguir el idioma (R-3f7a9c21).

``FileExplorer.set_project_path()`` escribía «Sin proyecto» en duro cuando no
había proyecto, así que la cabecera se veía en español en los catorce idiomas.
``editor.no_project`` existía en el catálogo pero seguía en inglés; ahora el
panel usa la clave y los doce catálogos la traducen.
"""

import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")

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
EDITOR_KEYS = ("editor.project", "editor.no_project")

#: «Project» es también la palabra neerlandesa, no una traducción perdida.
_COGNATES = {("nl", "editor.project")}

_APP = None


def _app():
    global _APP
    from PyQt6.QtWidgets import QApplication

    if QApplication.instance() is None:
        _APP = QApplication([])
    return QApplication.instance()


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
def offline_english(monkeypatch):
    """Interfaz en inglés sin red: ni caché de traducción ni traducción automática."""
    import lib.i18n as i18n_module
    import lib.pm_data as pm_data

    class _EmptyStore:
        def get_translation_cache(self, lang):
            return {}

        def set_translation_cache_entry(self, *args, **kwargs):
            return None

        def save(self):
            return True

    previous = i18n_module.i18n.get_current_lang()
    monkeypatch.setattr(pm_data, "get_pm_data", lambda: _EmptyStore())
    monkeypatch.setattr(i18n_module.i18n, "_auto_translate", False)
    monkeypatch.setattr(i18n_module.i18n, "_translator", None)
    i18n_module.i18n.initialize(_app(), "en")
    try:
        yield
    finally:
        i18n_module.i18n.load_translation(previous)


def test_empty_header_follows_the_language_offline(offline_english):
    """Con la interfaz en inglés, un explorador vacío no puede decir «Sin proyecto»."""
    _app()
    from pmCodeEditor import FileExplorer

    panel = FileExplorer()
    try:
        panel.set_project_path(None)
        assert panel.header.text() == "No project"
    finally:
        panel.deleteLater()


def test_editor_labels_are_translated_in_every_catalog():
    english = _catalog("en")
    offenders = {}
    for code in LANGUAGES:
        if code == "en":
            continue
        catalog = _catalog(code)
        missing = sorted(key for key in EDITOR_KEYS if key not in catalog)
        untranslated = sorted(
            key
            for key in EDITOR_KEYS
            if catalog.get(key) == english.get(key) and (code, key) not in _COGNATES
        )
        if missing or untranslated:
            offenders[code] = {"missing": missing, "untranslated": untranslated}
    assert offenders == {}, f"claves del editor sin traducir: {offenders}"
