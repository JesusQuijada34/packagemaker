# -*- coding: utf-8 -*-
"""Cambiar de idioma debe retraducir la interfaz en el acto (R-8a3f1c72).

El reporte del propietario: al pasar a inglés sólo cambiaban el sidebar, su
descripción, el interruptor de sandbox y el selector de motor; las páginas de
creación, compilación, configuración y «Acerca de» seguían en español.

Estos tests usan la ventana real y cuentan cuántos textos visibles quedan sin
traducir. Se permite una lista corta de marcas y valores que son iguales en
todos los idiomas por diseño.
"""

import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import (  # noqa: E402
    QApplication,
    QCheckBox,
    QComboBox,
    QGroupBox,
    QLabel,
    QPushButton,
    QRadioButton,
    QTabWidget,
)

_APP = None


def _app():
    global _APP
    if QApplication.instance() is None:
        _APP = QApplication([])
    return QApplication.instance()


# Nombres propios, marcas, licencia y valores: iguales en todos los idiomas.
_ALLOWED = {
    "influent package maker",
    "influent package maker v3.2.7-26.05-20.13",
    "blindcube",
    "blindcube v2.1",
    "gnu gpl v3",
    "qt 6.12.1 (pyqt6)",
    "jesus daviel",
    "moonfix",
    "aide",
    "linux",
    "windows (knosthalij)",
    "linux (danenone)",
    "general",
    "framework:",
}


def _visible_texts(win):
    widgets = (
        win.findChildren(QLabel)
        + win.findChildren(QPushButton)
        + win.findChildren(QCheckBox)
        + win.findChildren(QRadioButton)
        + win.findChildren(QGroupBox)
    )
    texts = {}
    for w in widgets:
        try:
            t = (w.text() or "").strip()
        except (RuntimeError, AttributeError):
            continue
        if t:
            texts[id(w)] = t
    for combo in win.findChildren(QComboBox):
        for i in range(combo.count()):
            texts[(id(combo), i)] = combo.itemText(i).strip()
    for tabs in win.findChildren(QTabWidget):
        for i in range(tabs.count()):
            texts[(id(tabs), i)] = tabs.tabText(i).strip()
    return {k: v for k, v in texts.items() if v}


def _placeholder_texts(win):
    """Textos visibles que aún muestran un marcador sin rellenar ``{algo}``."""
    pattern = re.compile(r"\{[A-Za-z_][A-Za-z0-9_]*\}")
    return sorted(t for t in _visible_texts(win).values() if pattern.search(t))


def _untranslated(win):
    """Textos que siguen en español tras cambiar a inglés."""
    import lib.i18n as i18n

    i18n.i18n.load_translation("es")
    win.apply_ui_language()
    before = _visible_texts(win)

    i18n.i18n.load_translation("en")
    win.apply_ui_language()
    after = _visible_texts(win)

    stuck = []
    for key, text in before.items():
        if after.get(key) != text:
            continue  # sí cambió
        lowered = text.lower()
        if lowered in _ALLOWED:
            continue
        if not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3,}", text):
            continue
        if text.startswith(("http", "/", "C:", "~")):
            continue
        # Valores crudos del sistema (ids, rutas, versiones, nombres de clave)
        if re.fullmatch(r"[0-9a-fA-F-]{8,}", text) or " " not in text and "_" in text:
            continue
        if re.fullmatch(r"[\d.\-+]+", text):
            continue
        stuck.append(text)
    return stuck, before


@pytest.fixture(scope="module")
def window():
    _app()
    import lib.i18n as i18n
    import packagemaker as pm

    previous = i18n.i18n.get_current_lang()
    i18n.i18n.initialize(QApplication.instance(), "es")
    win = pm.PackageTodoGUI()
    yield win
    # Dejar el idioma como estaba: otros tests comparan textos y fallarían.
    i18n.i18n.load_translation(previous)
    win.close()


def test_switching_language_retranslates_almost_everything(window):
    stuck, before = _untranslated(window)
    assert before, "la ventana no expone textos: el test no probaría nada"
    assert len(stuck) <= 3, f"quedan {len(stuck)} textos sin traducir: {stuck}"


def test_pages_keep_the_users_typed_text(window):
    """Retraducir no debe pisar lo que el usuario escribió en un campo."""
    from PyQt6.QtWidgets import QLineEdit

    import lib.i18n as i18n

    field = window.findChild(QLineEdit, "") or None
    if field is None:
        fields = [f for f in window.findChildren(QLineEdit) if not f.isReadOnly()]
        field = fields[0] if fields else None
    if field is None:
        pytest.skip("la ventana no tiene campos editables")

    i18n.i18n.load_translation("es")
    field.setText("mi empresa S.L.")
    i18n.i18n.load_translation("en")
    window.apply_ui_language()
    assert field.text() == "mi empresa S.L."


def test_retranslation_keeps_interpolated_values():
    """Retraducir una plantilla no puede borrar el valor ya interpolado.

    ``main()`` llama a ``apply_ui_language()`` tras crear la ventana, así que la
    etiqueta «Versión 3.2.7-…» de Acerca de se convertía en «Versión {version}»
    en el propio arranque (R-2c8e1f74).
    """
    from lib.i18n import i18n, tr
    from lib.live_i18n import retranslate_widget, translated_text

    previous = i18n.get_current_lang()
    try:
        i18n.load_translation("es")
        label = QLabel(tr("about.version").format(version="3.2.7-26.05-20.13"))
        retranslate_widget(label)
        assert label.text() == "Versión 3.2.7-26.05-20.13"

        i18n.load_translation("en")
        retranslate_widget(label)
        assert label.text() == "Version 3.2.7-26.05-20.13"
        assert translated_text("texto que no es una traducción") is None
    finally:
        i18n.load_translation(previous)


def test_no_visible_text_keeps_unresolved_placeholders(window):
    """Ningún texto visible debe quedar con ``{marcador}`` sin rellenar."""
    import lib.i18n as i18n

    previous = i18n.i18n.get_current_lang()
    try:
        for code in ("es", "en", "fr", "ja"):
            i18n.i18n.load_translation(code)
            window.apply_ui_language()
            assert _placeholder_texts(window) == [], code
    finally:
        i18n.i18n.load_translation(previous)


def test_reverse_index_resolves_every_language():
    """El índice inverso encuentra la clave venga el texto en el idioma que venga."""
    from lib import live_i18n

    live_i18n.invalidate_cache()
    assert live_i18n.key_for("Diagnosticar") == "moonfix.scan"
    assert live_i18n.key_for("Diagnose") == "moonfix.scan"
    assert live_i18n.key_for("診断") == "moonfix.scan"
    assert live_i18n.key_for("texto que no es una traducción") is None


def test_templates_are_resolved_not_left_in_spanish():
    """«Versión 3.2.7…» es una plantilla: también debe retraducirse."""
    from lib import live_i18n

    live_i18n.invalidate_cache()
    assert live_i18n.key_for("Versión 3.2.7-26.05-20.13") == "about.version"
    assert live_i18n.key_for("Version 3.2.7-26.05-20.13") == "about.version"


def _use_language(code: str):
    """Deja el catálogo en ``code`` con una QApplication viva."""
    import lib.i18n as i18n

    _app()
    i18n.i18n.initialize(QApplication.instance(), code, auto_translate=False)


def test_bound_key_wins_over_an_ambiguous_translation():
    """Dos claves con el mismo texto no pueden robarse la traducción.

    «Salir» es ``github.logout`` («Sign out») y también ``updater.exit``
    («Exit»). Sin la clave, retraducir el botón de cerrar sesión mostraba
    «Exit», y «Ajustes» volvía como «Configuración» tras pasar por inglés.
    """
    from lib.i18n import i18n, tr
    from lib.live_i18n import bind_key, retranslate_widget

    previous = i18n.get_current_lang()
    try:
        _use_language("es")
        label = QLabel(tr("github.logout"))
        bind_key(label, "github.logout")
        button = QPushButton(tr("aide.settings"))
        bind_key(button, "aide.settings")

        i18n.load_translation("en")
        retranslate_widget(label)
        retranslate_widget(button)
        assert label.text() == "Sign out"
        assert button.text() == "Settings"

        i18n.load_translation("es")
        retranslate_widget(label)
        retranslate_widget(button)
        assert label.text() == "Salir"
        assert button.text() == "Ajustes"
    finally:
        i18n.load_translation(previous)


def test_bound_key_yields_when_the_label_changes():
    """Una etiqueta de estado no queda clavada en la clave con la que nació."""
    from lib.i18n import i18n, tr
    from lib.live_i18n import bind_key, retranslate_widget

    previous = i18n.get_current_lang()
    try:
        _use_language("es")
        status = QLabel(tr("manager.compiling_status"))
        bind_key(status, "manager.compiling_status")
        status.setText(tr("common.ok"))

        i18n.load_translation("en")
        retranslate_widget(status)
        assert status.text() == "OK"
    finally:
        i18n.load_translation(previous)


def test_landing_assistant_shows_done_not_ready():
    """El botón final del asistente decía «Ready» por la clave hermana."""
    from lib.i18n import i18n
    from lib.landing_assistant import LandingAssistant
    from lib.live_i18n import retranslate_tree

    previous = i18n.get_current_lang()
    panel = None
    try:
        _use_language("es")
        panel = LandingAssistant(browser_name="Firefox")
        panel.start_flow("token")
        while panel._step < len(panel._steps) - 1:
            panel._next_step()
        assert panel.next_button.text() == "Listo"

        i18n.load_translation("en")
        retranslate_tree(panel)
        assert panel.next_button.text() == "Done"
        assert panel.back_button.text() == "Back"
    finally:
        i18n.load_translation(previous)
        if panel is not None:
            panel.close()
