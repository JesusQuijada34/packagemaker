# -*- coding: utf-8 -*-
"""El arranque no debe retraducir la interfaz ni compilar plantillas de más.

Issue #29 (`StartupLag`): la fase «idioma de la interfaz» costaba 2,20 s en un
equipo de dos núcleos. La ventana se construye ya con ``tr()`` en el idioma
activo, así que la primera llamada a ``apply_ui_language()`` recorría y
retraducía los ~700 widgets para dejarlos exactamente igual, y además
``live_i18n`` compilaba de golpe las ~2.100 plantillas de los catorce
catálogos aunque el texto no fuese una plantilla.
"""

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication, QLabel  # noqa: E402

_APP = None


def _app():
    global _APP
    if QApplication.instance() is None:
        _APP = QApplication([])
    return QApplication.instance()


@pytest.fixture
def window():
    _app()
    import lib.i18n as i18n
    import packagemaker as pm

    previous = i18n.i18n.get_current_lang()
    i18n.i18n.initialize(QApplication.instance(), "es")
    win = pm.PackageTodoGUI()
    try:
        yield win
    finally:
        i18n.i18n.load_translation(previous)
        win.close()


def test_apply_ui_language_skips_the_tree_when_nothing_changed(window, monkeypatch):
    """La primera llamada tras construir la ventana no recorre el árbol."""
    import lib.live_i18n as live_i18n
    import lib.i18n as i18n

    calls = []
    original = live_i18n.retranslate_tree

    def counting(root):
        calls.append(root)
        return original(root)

    monkeypatch.setattr(live_i18n, "retranslate_tree", counting)

    window.apply_ui_language()
    assert calls == [], "retraducir un árbol que ya está en el idioma activo es trabajo perdido"

    i18n.i18n.load_translation("en")
    assert calls, "un cambio real de idioma sí debe retraducir el árbol"

    before = len(calls)
    window.apply_ui_language()
    assert len(calls) == before, "sin cambio de idioma no se vuelve a recorrer el árbol"


def test_apply_ui_language_still_fixes_a_real_language_change(window):
    """Saltarse el recorrido redundante no puede dejar textos en el idioma viejo."""
    import lib.i18n as i18n

    try:
        window.page_about  # construida en español antes de cambiar de idioma
        i18n.i18n.load_translation("en")
        window.apply_ui_language()
        texts = [w.text() for w in window.findChildren(QLabel)]
        assert "Versión 3.2.7-26.05-20.13" not in texts
        assert any("Version 3.2.7-26.05-20.13" in t for t in texts)
    finally:
        i18n.i18n.load_translation("es")
        window.apply_ui_language()


def test_template_matching_does_not_compile_every_catalog_template(monkeypatch):
    """Un texto que no es plantilla no debe compilar las ~2.100 plantillas."""
    import lib.live_i18n as live_i18n

    live_i18n.invalidate_cache()
    compiled = []
    original = live_i18n.re.compile

    def counting(*args, **kwargs):
        compiled.append(args[0] if args else "")
        return original(*args, **kwargs)

    monkeypatch.setattr(live_i18n.re, "compile", counting)

    assert live_i18n.key_for("texto que no es una traducción") is None
    assert len(compiled) < 10, f"se compilaron {len(compiled)} plantillas para un texto cualquiera"


def test_template_matching_still_resolves_interpolated_labels():
    """La optimización conserva la resolución de plantillas en varios idiomas."""
    import lib.live_i18n as live_i18n

    live_i18n.invalidate_cache()
    assert live_i18n.key_for("Versión 3.2.7-26.05-20.13") == "about.version"
    assert live_i18n.key_for("Version 3.2.7-26.05-20.13") == "about.version"
    assert live_i18n.key_for("Diagnosticar") == "moonfix.scan"
    assert live_i18n.key_for("診断") == "moonfix.scan"
