# -*- coding: utf-8 -*-
"""Issue #34: la barra de acciones debe seguir el tema claro/oscuro.

En modo claro la barra conservaba el velo blanco del cristal y el título
blanco, así que quedaba invisible salvo por la sombra del texto. Estas pruebas
piden el QSS del tema y comprueban que la ventana repinta todas las barras,
incluidas las páginas que todavía no existían al aplicar el tema.
"""

import pytest

QtWidgets = pytest.importorskip("PyQt6.QtWidgets")

from lib import design_tokens as tokens  # noqa: E402
from lib import page_action_bar as pab  # noqa: E402


@pytest.fixture()
def window(_qt_app):
    import lib.i18n as i18n
    import packagemaker

    i18n.i18n.initialize(_qt_app, "es")
    win = packagemaker.PackageTodoGUI()
    win.resize(1024, 720)
    yield win
    win.close()
    _qt_app.processEvents()


def test_bar_uses_a_gray_surface_in_light_theme():
    light = pab.action_bar_qss(False)
    dark = pab.action_bar_qss(True)
    assert tokens.LIGHT_SURFACE_HOVER in light
    assert tokens.LIGHT_BORDER in light
    assert "rgba(255,255,255,0.04)" in dark
    assert tokens.LIGHT_SURFACE_HOVER not in dark


def test_title_and_subtitle_are_dark_on_light():
    assert tokens.LIGHT_TEXT in pab.action_bar_title_qss(False)
    assert "#f5f7fb" in pab.action_bar_title_qss(True)
    assert tokens.LIGHT_TEXT_DIM in pab.action_bar_subtitle_qss(False)
    assert tokens.TEXT_DIM in pab.action_bar_subtitle_qss(True)


def test_secondary_action_button_is_light_on_light_theme():
    light = pab.action_button_qss("secondary", False)
    dark = pab.action_button_qss("secondary", True)
    assert "background-color: #FFFFFF" in light
    assert f"background-color: {tokens.SURFACE}" in dark


def test_apply_theme_repaints_every_built_bar(window):
    window.page_create  # construye la página y su barra
    window.page_config
    bar = window.page_create._pm_action_bar

    window.last_theme_mode = "light"
    window.apply_theme()
    assert tokens.LIGHT_SURFACE_HOVER in bar.styleSheet()
    assert tokens.LIGHT_TEXT in window.create_bar_title.styleSheet()

    window.last_theme_mode = "dark"
    window.apply_theme()
    assert "rgba(255,255,255,0.04)" in bar.styleSheet()
    assert tokens.LIGHT_SURFACE_HOVER not in bar.styleSheet()


def test_pages_built_after_the_theme_switch_are_born_styled(window):
    window.last_theme_mode = "light"
    window.apply_theme()

    # ``page_aide`` se construye aquí por primera vez (R-6d1e4a83).
    bar = window.page_aide._pm_action_bar
    assert tokens.LIGHT_SURFACE_HOVER in bar.styleSheet()
    assert tokens.LIGHT_TEXT in window.page_aide.bar_title.styleSheet()


def test_reapplying_the_same_bar_theme_does_not_repolish(window, _qt_app):
    """El arranque aplica el tema dos veces; la segunda no debe re-pulir.

    ``apply_action_bar_theme`` reinstalaba las hojas de la barra y sus botones
    aunque fueran idénticas, así que la segunda pasada del tema re-pulía el
    árbol de cada barra sin cambiar un píxel (R-6d1e4a83).
    """
    from PyQt6.QtCore import QCoreApplication, QEvent, QObject

    class StyleCounter(QObject):
        def __init__(self):
            super().__init__()
            self.count = 0

        def eventFilter(self, obj, event):
            if event.type() == QEvent.Type.StyleChange:
                self.count += 1
            return False

    window.page_create  # construye la página y su barra
    bar = window.page_create._pm_action_bar
    button = window.btn_create_action
    _qt_app.processEvents()

    pab.apply_action_bar_theme(True, "#0078D4")
    _qt_app.processEvents()
    # El primer cambio de hoja encola StyleChange; en una suite cargada puede
    # entregarse después de instalar los contadores y contarse como si lo
    # hubiera provocado la segunda pasada.
    QCoreApplication.sendPostedEvents(None, QEvent.Type.StyleChange)
    _qt_app.processEvents()

    bar_counter = StyleCounter()
    button_counter = StyleCounter()
    bar.installEventFilter(bar_counter)
    button.installEventFilter(button_counter)

    pab.apply_action_bar_theme(True, "#0078D4")
    _qt_app.processEvents()
    assert bar_counter.count == 0
    assert button_counter.count == 0

    pab.apply_action_bar_theme(False, "#0078D4")
    _qt_app.processEvents()
    assert bar_counter.count >= 1
    assert button_counter.count >= 1
