# -*- coding: utf-8 -*-
"""R-7c4b1e92 / issue #34: controles y barra de acciones en tema claro.

El tema claro heredaba QSS de la variante oscura: los campos de configuración
usaban ``SURFACE`` oscuro, la barra de acciones pintaba un blanco translúcido
invisible sobre la página clara y su título seguía en blanco. La hoja del
``QStackedWidget`` se aplicaba además sin selector, pisando el fondo y el borde
de todos los descendientes.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from lib import design_tokens as tokens  # noqa: E402
from lib import fluent_theme as theme  # noqa: E402

try:
    from PyQt6.QtWidgets import (  # noqa: E402
        QApplication,
        QHBoxLayout,
        QLineEdit,
        QStackedWidget,
        QWidget,
    )

    PYQT6_AVAILABLE = True
except ImportError:  # pragma: no cover - entorno sin Qt
    PYQT6_AVAILABLE = False


@pytest.fixture
def app():
    if not PYQT6_AVAILABLE:
        pytest.skip("PyQt6 no está instalado")
    instance = QApplication.instance() or QApplication([])
    yield instance
    theme.set_theme_dark(True)


def test_content_surface_rule_is_scoped_to_the_stack():
    """Sin selector, Qt aplica el fondo de la página a cada control hijo."""
    sheet = theme.content_surface_stylesheet(False)
    assert sheet.startswith("QStackedWidget{"), sheet
    assert not sheet.startswith("background"), sheet
    assert "245, 247, 251" in sheet


def test_config_fields_use_light_surface_and_dark_text():
    light = theme.conf_field_stylesheet(dark=False)
    dark = theme.conf_field_stylesheet(dark=True)
    assert "#FFFFFF" in light
    assert tokens.SURFACE not in light
    assert "#000000" in light
    assert tokens.SURFACE in dark
    assert light != dark


def test_inputs_buttons_and_checkboxes_build_light_variants():
    light_input = tokens.input_qss(dark=False)
    dark_input = tokens.input_qss(dark=True)
    assert "#FFFFFF" in light_input
    assert "#242426" not in light_input
    assert tokens.SURFACE not in light_input
    assert light_input != dark_input

    light_button = tokens.secondary_button_qss(dark=False)
    assert tokens.SURFACE not in light_button
    assert light_button != tokens.secondary_button_qss(dark=True)

    light_check = tokens.checkbox_qss(dark=False)
    assert tokens.TEXT_MUTED not in light_check
    assert light_check != tokens.checkbox_qss(dark=True)


def test_help_and_profile_text_use_light_colours():
    from lib import help_page, profile_page

    assert tokens.LIGHT_TEXT_MUTED in help_page._body_qss(False)
    assert tokens.TEXT_SOFT not in help_page._body_qss(False)
    assert tokens.LIGHT_TEXT in help_page._card_title_qss(False)
    assert tokens.LIGHT_TEXT_MUTED in profile_page._soft_qss(False)
    assert tokens.LIGHT_TEXT_DIM in profile_page._dim_qss(False)


def test_page_action_bar_paints_grey_and_dark_title_in_light_mode():
    from lib import page_action_bar as bar

    theme.set_theme_dark(False)
    light_bar = bar._bar_qss()
    assert "rgba(255,255,255,0.04)" not in light_bar
    assert tokens.LIGHT_SURFACE_HOVER in light_bar
    assert tokens.LIGHT_TEXT in bar._title_qss()
    assert tokens.LIGHT_TEXT_DIM in bar._subtitle_qss()

    theme.set_theme_dark(True)
    assert "rgba(255,255,255,0.04)" in bar._bar_qss()
    assert "#f5f7fb" in bar._title_qss()


def test_light_input_is_painted_white_inside_the_page_stack(app):
    """Reproduce el síntoma: un input dentro de la pila no debe salir oscuro."""
    theme.set_theme_dark(False)
    root = QWidget()
    root.setStyleSheet(theme.applyget("#0078D4", False))

    stack = QStackedWidget(root)
    stack.setStyleSheet(theme.content_surface_stylesheet(False))

    page = QWidget()
    layout = QHBoxLayout(page)
    field = QLineEdit()
    field.setStyleSheet(tokens.input_qss(dark=False))
    layout.addWidget(field)
    stack.addWidget(page)
    stack.setCurrentWidget(page)

    root.resize(360, 100)
    root.show()
    app.processEvents()

    image = field.grab().toImage()
    color = image.pixelColor(field.width() // 2, field.height() // 2)
    assert color.red() > 240 and color.green() > 240 and color.blue() > 240, color.name()

    root.close()
