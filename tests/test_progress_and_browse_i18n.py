# -*- coding: utf-8 -*-
"""Textos de interfaz que quedaban fijos en español (R-2f4b8c61).

Dos avisos visibles no pasaban por ``tr()``:

- el título del selector de carpeta del asistente de proyecto
  (``QFileDialog.getExistingDirectory``);
- el mensaje del diálogo de progreso cuando el equipo tarda en reportar avance.

Con la interfaz en cualquier otro idioma se mostraban en español.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication  # noqa: E402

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

_APP = None


def _ensure_app():
    """Conserva una referencia a la QApplication durante la sesión de pruebas."""
    global _APP
    _APP = QApplication.instance() or QApplication([])
    return _APP


def _catalog(code):
    return json.loads((LANG_DIR / f"{code}.json").read_text(encoding="utf-8"))


@pytest.fixture()
def language():
    app = _ensure_app()
    i18n.i18n.initialize(app, "es")
    previous = i18n.i18n.get_current_lang()

    def switch(code):
        assert i18n.i18n.load_translation(code)
        return code

    try:
        yield switch
    finally:
        i18n.i18n.load_translation(previous)


def test_slow_environment_key_is_translated_in_every_language():
    english = _catalog("en")["common"]["slow_environment"]
    missing = []
    untranslated = []
    for code in LANGUAGES:
        value = _catalog(code).get("common", {}).get("slow_environment")
        if not value:
            missing.append(code)
        elif code not in ("en",) and value == english:
            untranslated.append(code)
    assert missing == [], f"idiomas sin common.slow_environment: {missing}"
    assert untranslated == [], f"sin traducir: {untranslated}"


def test_progress_dialog_uses_the_active_catalog(language):
    from lib.ios_progress_dialog import IOSProgressDialog

    language("fr")
    expected = _catalog("fr")["common"]["slow_environment"]
    dialog = IOSProgressDialog(None, "Tarea")
    try:
        dialog._on_slow_environment()
        assert dialog.message_label.text() == expected
        assert expected != _catalog("es")["common"]["slow_environment"]
    finally:
        dialog.deleteLater()


def test_browse_location_uses_the_translated_folder_title(language, monkeypatch):
    language("fr")
    expected = _catalog("fr")["common"]["select_folder"]
    captured = []

    def fake_get_existing_directory(parent, title, *args, **kwargs):
        captured.append(title)
        return ""

    monkeypatch.setattr(
        dashboard.QFileDialog,
        "getExistingDirectory",
        staticmethod(fake_get_existing_directory),
    )
    wizard = dashboard.NewProjectWizard()
    try:
        wizard.browse_location()
    finally:
        wizard.deleteLater()

    assert captured == [expected]
    assert captured != ["Seleccionar ubicacion"]


def test_modules_no_longer_hardcode_the_old_literals():
    progress_source = (ROOT / "lib" / "ios_progress_dialog.py").read_text(
        encoding="utf-8"
    )
    dashboard_source = (ROOT / "lib" / "pm_dashboard.py").read_text(encoding="utf-8")
    assert "El entorno es lento; midiendo el progreso real" not in progress_source
    assert '"Seleccionar ubicacion"' not in dashboard_source
