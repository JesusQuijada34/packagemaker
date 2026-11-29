# -*- coding: utf-8 -*-
"""El diálogo «Abrir con…» debe estar traducido en los catálogos (R-6a1f3d82).

Sus etiquetas llamaban a ``tr()`` con el texto español en lugar de una clave.
``tr()`` resuelve una cadena que no es clave buscando ese mismo texto como valor
del catálogo español, y «Abrir con...», «Solo una vez», «Siempre»,
«Predeterminado», «Editar con» y «Error al abrir el proyecto» no existían en
``lang/es.json``: el diálogo se quedaba en español. Con la traducción automática
activada y red disponible parecía traducido, pero sin conexión volvía al
español, así que la corrección no puede depender de la red.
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
LANGUAGES = ("es", "en", "fr", "de", "it", "pt", "nl", "pl", "tr", "ru", "ja", "ko", "zh", "ar")
DIALOG_KEYS = (
    "openwith.title",
    "openwith.default",
    "openwith.project",
    "openwith.once",
    "openwith.always",
    "openwith.edit_with",
    "openwith.error_open",
)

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
    # ``load_translation`` sin ``initialize`` devuelve False y deja el idioma
    # anterior: la interfaz seguiría en español y la prueba no probaría nada.
    i18n_module.i18n.initialize(_app(), "en")
    try:
        yield
    finally:
        i18n_module.i18n.load_translation(previous)


def _build_dialog():
    from lib.openWithDialog import OpenWithDialog

    return OpenWithDialog(
        parent=None, project_path="/tmp/pm-openwith", project_name="Demo"
    )


def test_dialog_labels_follow_the_language_offline(offline_english):
    _app()
    dialog = _build_dialog()
    try:
        assert dialog.windowTitle() == "Open with…"
        assert dialog.btn_cancel.text() == "Cancel"
        assert dialog.btn_once.text() == "Just once"
        assert dialog.btn_always.text() == "Always"
    finally:
        dialog.close()


def test_default_badge_and_edit_button_follow_the_language_offline(offline_english):
    """El distintivo de editor predeterminado y el botón «Editar con» también."""
    _app()
    from PyQt6.QtWidgets import QLabel

    import lib.openWithDialog as dialog_module

    dialog = _build_dialog()
    try:
        card = dialog_module.EditorCard(
            0,
            dialog_module.EditorInfo(
                name="demo",
                display_name="Demo",
                executable="/bin/true",
                icon_path="",
                priority=0,
            ),
            "/bin/true",
            True,
            dialog,
        )
        assert card.status_label.text() == "Default"

        dialog.btn_edit_project.setText(
            f"{dialog_module.tr('openwith.edit_with')} Demo"
        )
        assert dialog.btn_edit_project.text() == "Edit with Demo"
        assert any(
            label.text() == 'Project: "Demo"' for label in dialog.findChildren(QLabel)
        )
    finally:
        dialog.close()


def test_every_dialog_key_exists_in_every_catalog():
    catalogs = {code: _catalog(code) for code in LANGUAGES}
    missing = {
        code: sorted(key for key in DIALOG_KEYS if key not in catalog)
        for code, catalog in catalogs.items()
    }
    assert missing == {code: [] for code in LANGUAGES}, f"claves sin entrada: {missing}"


#: «Project» es la palabra neerlandesa, no una traducción perdida.
_COGNATES = {("nl", "openwith.project")}


def test_every_dialog_key_is_really_translated():
    """Ningún idioma puede quedar con el texto inglés del diálogo."""
    english = _catalog("en")
    offenders = {}
    for code in LANGUAGES:
        if code == "en":
            continue
        catalog = _catalog(code)
        untranslated = sorted(
            key
            for key in DIALOG_KEYS
            if catalog.get(key) == english.get(key) and (code, key) not in _COGNATES
        )
        if untranslated:
            offenders[code] = untranslated
    assert offenders == {}, f"claves sin traducir: {offenders}"
