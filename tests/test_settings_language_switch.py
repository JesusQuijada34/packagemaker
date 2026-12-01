# -*- coding: utf-8 -*-
"""Configuración: las páginas de detalle siguen el idioma aunque no se abran.

Q-020 (bugs.txt): al cambiar de idioma, la configuración seguía en español.
Las diez páginas de detalle se construyen de una vez al crear el panel, pero
sólo se emparentan con el navegador al abrirlas; ``retranslate_tree`` recorre el
árbol de la ventana, así que una página abierta por primera vez *después* del
cambio seguía en el idioma anterior. Los rótulos de sección añadían otro
problema: se guardaban en mayúsculas y el índice de traducciones resuelve por
valor, así que «APARIENCIA» no encontraba su clave.
"""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import (  # noqa: E402
    QApplication,
    QCheckBox,
    QComboBox,
    QGroupBox,
    QLabel,
    QPushButton,
    QRadioButton,
)

import lib.i18n as i18n  # noqa: E402
from lib import pm_data  # noqa: E402

_APP = None


def _ensure_app():
    """Qt aborta el proceso si la QApplication se recolecta a mitad de test."""
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication(sys.argv)
    return _APP


@pytest.fixture(scope="session")
def qt_app():
    app = _ensure_app()
    i18n.i18n.initialize(app, "es")
    return app


@pytest.fixture()
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setattr(pm_data, "_data_dir", lambda: tmp_path)
    store = pm_data.PMDataStore(path=tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", store)
    return store


@pytest.fixture()
def window(qt_app, isolated_store):
    import packagemaker as pm

    previous = i18n.i18n.get_current_lang()
    i18n.i18n.load_translation("es")
    win = pm.PackageTodoGUI()
    win.page_config  # las páginas se construyen al abrirlas (R-6d1e4a83)
    yield win
    i18n.i18n.load_translation(previous)
    win.close()
    qt_app.processEvents()


def _pump(app, seconds=0.5):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)


def _texts(widget):
    texts = []
    for cls in (QLabel, QPushButton, QCheckBox, QRadioButton, QGroupBox):
        for child in widget.findChildren(cls):
            try:
                text = (child.text() or "").strip()
            except (RuntimeError, AttributeError):
                continue
            if text:
                texts.append(text)
    for combo in widget.findChildren(QComboBox):
        for index in range(combo.count()):
            texts.append(combo.itemText(index).strip())
    return [text for text in texts if text]


def _catalog(name):
    data = json.loads((ROOT / "lang" / f"{name}.json").read_text(encoding="utf-8"))

    def flatten(node, prefix=""):
        for key, value in node.items():
            if isinstance(value, dict):
                yield from flatten(value, prefix + key + ".")
            else:
                yield prefix + key, value

    return dict(flatten(data))


def _spanish_only_texts():
    """Textos del catálogo español que cambian al pasar a inglés."""
    es = _catalog("es")
    en = _catalog("en")
    return {value for key, value in es.items() if value and en.get(key) != value}


#: El nombre de cada idioma en su propia lengua no se traduce.
_ALLOWED = {"Español"}


def test_unopened_detail_pages_follow_the_language(window, qt_app):
    panel = window.settings_panel
    i18n.i18n.load_translation("en")
    window.apply_ui_language()
    _pump(qt_app, 0.2)

    spanish = _spanish_only_texts()
    stuck = {}
    for key, page in panel._pages.items():
        found = sorted({t for t in _texts(page) if t in spanish} - _ALLOWED)
        if found:
            stuck[key] = found
    assert stuck == {}, f"páginas sin retraducir: {stuck}"


def test_section_captions_keep_uppercase_when_translated(window, qt_app):
    panel = window.settings_panel
    captions = [lbl.text() for lbl in panel._pages["appearance"].findChildren(QLabel)]

    i18n.i18n.load_translation("en")
    window.apply_ui_language()
    _pump(qt_app, 0.2)
    english = [lbl.text() for lbl in panel._pages["appearance"].findChildren(QLabel)]
    assert "APPEARANCE" in english
    assert "APARIENCIA" not in english

    i18n.i18n.load_translation("es")
    window.apply_ui_language()
    _pump(qt_app, 0.2)
    back = [lbl.text() for lbl in panel._pages["appearance"].findChildren(QLabel)]
    assert "APARIENCIA" in back
    assert captions[0].isupper()


def test_detail_opened_after_the_switch_shows_the_new_language(window, qt_app):
    panel = window.settings_panel
    i18n.i18n.load_translation("en")
    window.apply_ui_language()
    _pump(qt_app, 0.2)

    panel._open("privacy")
    _pump(qt_app, 0.8)
    texts = _texts(panel._pages["privacy"])
    assert "PRIVACY" in texts
    assert i18n.tr("config.telemetry_enabled") in texts
