# -*- coding: utf-8 -*-
"""La ventana del editor sigue el idioma de la interfaz (issue #14).

Los menús, la consola y el diálogo de búsqueda de ``pmCodeEditor`` escribían sus
rótulos en español a mano: con la interfaz en inglés (o en cualquiera de los
otros doce idiomas) el editor seguía en español. Ahora todos piden su texto a
``tr()`` y las claves ``editor.*`` están traducidas en los catorce catálogos.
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

#: Palabras que son la propia traducción en ese idioma, no una cadena sin
#: traducir: «Console» y «Help» se escriben igual en inglés.
_COGNATES = {
    ("es", "editor.deps_idle"),
    ("es", "editor.deps_ok"),
    ("es", "editor.env_portable"),
    ("es", "editor.metrics_imports"),
    ("fr", "editor.console_title"),
    ("it", "editor.console_title"),
    ("nl", "editor.console_title"),
    ("nl", "editor.menu_help"),
    ("fr", "editor.env_portable"),
    ("fr", "editor.metrics_classes"),
    ("fr", "editor.metrics_imports"),
    ("nl", "editor.metrics_imports"),
    ("nl", "editor.status_interpreter"),
    ("pt", "editor.metrics_classes"),
    ("pt", "editor.metrics_imports"),
    ("de", "editor.env_system"),
    ("de", "editor.file_type_text"),
    ("de", "editor.status_interpreter"),
    ("de", "editor.status_syntax_ok"),
    ("pl", "editor.env_system"),
    ("pl", "editor.status_interpreter"),
}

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


def _editor_keys():
    """Claves nuevas de esta corrección: menús, consola y búsqueda del editor."""
    from tools.translations_editor import EDITOR_UI_CURATED

    keys = set()
    for block in EDITOR_UI_CURATED.values():
        keys.update(block)
    return sorted(keys)


@pytest.fixture()
def offline_english(monkeypatch):
    """Interfaz en inglés y sin red: ninguna cadena puede caer a la fuente."""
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


def _plain(text):
    """Texto de un rótulo sin el atajo de teclado (``&Archivo`` → ``Archivo``)."""
    return text.replace("&", "")


def test_editor_menus_follow_the_language_offline(offline_english):
    _app()
    import pmCodeEditor

    window = pmCodeEditor.EditorWindow()
    try:
        menubar = window.menuBar()
        titles = [_plain(action.text()) for action in menubar.actions()]
        assert titles == ["File", "Edit", "View", "Tools", "Help"], titles

        file_actions = [_plain(action.text()) for action in menubar.actions()[0].menu().actions()]
        for expected in ("New", "Open...", "Open Project...", "Save", "Save as...", "Exit"):
            assert expected in file_actions, f"falta «{expected}»: {file_actions}"

        edit_actions = [_plain(action.text()) for action in menubar.actions()[1].menu().actions()]
        for expected in ("Undo", "Redo", "Cut", "Copy", "Paste", "Find...", "Go to line..."):
            assert expected in edit_actions, f"falta «{expected}»: {edit_actions}"

        tools_actions = [_plain(action.text()) for action in menubar.actions()[3].menu().actions()]
        for expected in ("Run script", "Compare files (Diff)", "Check syntax"):
            assert expected in tools_actions, f"falta «{expected}»: {tools_actions}"
    finally:
        window.deleteLater()


def test_console_panel_follows_the_language_offline(offline_english):
    _app()
    from PyQt6.QtWidgets import QLabel, QPushButton

    from pmCodeEditor import ConsolePanel

    panel = ConsolePanel()
    try:
        labels = [label.text() for label in panel.findChildren(QLabel)]
        assert "Console" in labels, labels
        buttons = [button.text() for button in panel.findChildren(QPushButton)]
        assert "Clear" in buttons and "Stop" in buttons, buttons
        assert panel.status_label.toolTip() == "Ready"
        panel._set_running(True)
        assert panel.status_label.toolTip() == "Running..."
        assert panel.input_field.placeholderText()
        assert panel.input_field.placeholderText() != "Comando Python o shell..."
        panel.set_python_path(sys.executable)
        assert panel.input_field.placeholderText().startswith("Python, pip (!cmd)")
    finally:
        panel.deleteLater()


def test_find_dialog_follows_the_language_offline(offline_english):
    _app()
    from PyQt6.QtWidgets import QLabel, QPushButton

    from pmCodeEditor import CodeEditor, FindDialog

    editor = CodeEditor()
    dialog = FindDialog(editor)
    try:
        assert dialog.windowTitle() == "Find and Replace"
        labels = [label.text() for label in dialog.findChildren(QLabel)]
        assert "Find:" in labels and "Replace:" in labels, labels
        buttons = [button.text() for button in dialog.findChildren(QPushButton)]
        assert "Find next" in buttons and "Replace all" in buttons, buttons
        assert dialog.find_input.placeholderText() == "Text to find..."
    finally:
        dialog.deleteLater()
        editor.deleteLater()


def test_editor_process_loads_the_configured_language(monkeypatch):
    """`openWithDialog` lanza el editor como proceso propio (``main()``).

    Sin cargar el catálogo, ``tr()`` devolvía la clave cruda y los menús se
    veían como «editor.menu_file».
    """
    _app()
    import lib.i18n as i18n_module
    import lib.pm_data as pm_data
    import pmCodeEditor

    class _Store:
        def __init__(self, values):
            self._values = values

        def get_user(self, key, default=None):
            return self._values.get(key, default)

    previous = i18n_module.i18n.get_current_lang()
    monkeypatch.setattr(
        pm_data, "get_pm_data", lambda: _Store({"language": "fr", "auto_translate": False})
    )
    monkeypatch.setattr(i18n_module.i18n, "_auto_translate", False)
    monkeypatch.setattr(i18n_module.i18n, "_translator", None)
    try:
        assert pmCodeEditor._init_i18n(_app()) == "fr"
        assert pmCodeEditor.tr("editor.menu_file") == "&Fichier"
    finally:
        i18n_module.i18n.load_translation(previous)


def test_replace_count_message_keeps_its_placeholder():
    """El aviso usa ``{count}``: una traducción sin el marcador perdería el dato."""
    english = _catalog("en")
    source = _catalog("es")
    assert "{count}" in source["editor.replace_done_message"]
    assert "{count}" in english["editor.replace_done_message"]
    for code in LANGUAGES:
        if code in ("es", "en"):
            continue
        text = _catalog(code).get("editor.replace_done_message", "")
        assert "{count}" in text, f"{code} perdió el recuento: {text!r}"


def test_every_editor_key_is_translated_in_every_catalog():
    english = _catalog("en")
    keys = _editor_keys()
    assert keys, "no hay claves editor.* en el catálogo español"
    offenders = {}
    for code in LANGUAGES:
        if code == "en":
            continue
        catalog = _catalog(code)
        missing = sorted(key for key in keys if key not in catalog)
        untranslated = sorted(
            key
            for key in keys
            if catalog.get(key) is not None
            and catalog.get(key) == english.get(key)
            and (code, key) not in _COGNATES
        )
        if missing or untranslated:
            offenders[code] = {"missing": missing, "untranslated": untranslated}
    assert offenders == {}, f"claves del editor sin traducir: {offenders}"


def test_editor_ui_has_no_hardcoded_spanish_labels():
    """Guarda contra la regresión: estos rótulos se escribían en duro."""
    source = (ROOT / "pmCodeEditor.py").read_text(encoding="utf-8")
    literals = (
        'QLabel("Consola")',
        'QPushButton("Limpiar")',
        'QPushButton("Detener")',
        'setPlaceholderText("Comando Python o shell...")',
        'QAction("&Nuevo", self)',
        'QAction("Cor&tar", self)',
        '"Herra&mientas"',
        'setWindowTitle("Buscar y Reemplazar")',
        'QPushButton("Buscar siguiente")',
        'QPushButton("Reemplazar todo")',
    )
    found = [literal for literal in literals if literal in source]
    assert found == [], f"rótulos del editor sin traducir: {found}"
