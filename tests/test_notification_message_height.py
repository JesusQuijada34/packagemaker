# -*- coding: utf-8 -*-
"""R-1c9f4a72: el alto del mensaje sale de la etiqueta que lo pinta.

``_measure_message()`` medía con ``QFontMetrics.boundingRect``, pero la
etiqueta pinta con ``QTextLayout``. En algunos textos (un tabulador y una raya
pegados a un salto, por ejemplo) el rectángulo medido se queda una línea corto:
la tarjeta fijaba 42 px para un mensaje que necesitaba 56 y la última línea se
perdía sin puntos suspensivos ni botón de ampliar. El síntoma es el del issue
#136: «un aviso se ve incompleto».
"""

import pytest

from lib.notification_types import NotificationData

HASH = (
    "sha256:9f2b7c41d4e8a1b6c3d5e7f90a2b4c6d8e0f1a3b5c7d9e1f3a5b7c9d1e3f5a7b"
)

#: Textos donde la medición por ``boundingRect`` se quedaba corta.
UNDER_MEASURED = [
    f"{HASH} build \t — <br>",
    f"{HASH} build \t error ñ linea \n ñ — ü C:\\Users\\demo\\dist\\app.exe \n",
    "linea \t — <br> build " + HASH,
]

#: Un mensaje que de verdad ocupa más de las tres líneas plegadas.
OVERFLOWING = (
    f"{HASH} build \t error ñ linea \n — ü C:\\Users\\demo\\dist\\app.exe \n"
) * 3


@pytest.fixture
def app():
    QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
    application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield application
    application.processEvents()


def _widget(message, title="Build"):
    from lib.notification_card import NotificationWidget

    widget = NotificationWidget(NotificationData(title=title, message=message))
    widget.show()
    return widget


def _painted_height(widget):
    """Alto que ocupa el mensaje al pintarse, medido con el mismo motor.

    ``QLabel.heightForWidth()`` no sirve de oráculo: ignora los cortes
    invisibles que inserta ``_wrappable_text()`` y, con un alto fijo ya
    aplicado, devuelve ese alto en vez del que necesita el texto (R-3b7d1c84).
    ``QLabel`` pinta con un ``QTextDocument``, así que el alto real sale de ahí.
    """
    QtGui = pytest.importorskip("PyQt6.QtGui")
    from lib.notification_card import NotificationWidget

    document = QtGui.QTextDocument()
    document.setDocumentMargin(0)
    document.setDefaultFont(widget.message_label.font())
    document.setPlainText(widget._display_message)
    document.setTextWidth(NotificationWidget.TEXT_WIDTH_HOVERED)
    return int(document.size().height())


@pytest.mark.parametrize("message", UNDER_MEASURED)
def test_measured_height_covers_what_the_label_paints(app, message):
    widget = _widget(message)
    try:
        app.processEvents()
        full, collapsed = widget._measure_message()
        assert full >= _painted_height(widget)
        assert collapsed >= min(full, widget.message_label.fontMetrics().lineSpacing())
    finally:
        widget.deleteLater()


def test_overflowing_message_offers_the_expand_button(app):
    widget = _widget(OVERFLOWING)
    try:
        app.processEvents()
        assert _painted_height(widget) > widget.message_label.height()
        assert widget.expand_btn.isVisible()
    finally:
        widget.deleteLater()


def test_expanding_shows_every_line(app):
    widget = _widget(OVERFLOWING)
    try:
        app.processEvents()
        widget._toggle_expanded()
        app.processEvents()
        assert widget.message_label.height() >= _painted_height(widget)
        assert widget._message_clamped is False
    finally:
        widget.deleteLater()


def test_short_message_still_uses_one_line(app):
    widget = _widget("Proyecto creado")
    try:
        app.processEvents()
        full, collapsed = widget._measure_message()
        assert full == collapsed == widget.message_label.fontMetrics().height()
        assert widget.expand_btn.isHidden()
    finally:
        widget.deleteLater()


#: Un token sin espacios se parte con cortes invisibles; el ancho del trozo
#: depende del glifo. Estos largos dejan trozos pegados al límite de la
#: columna, que es donde ``QLabel.heightForWidth()`` se quedaba corto.
EDGE_TOKENS = [
    "sha256:" + "f" * 200,
    "f" * 180,
    "9" * 212,
    "a" * 124 + "b" * 60,
]


@pytest.mark.parametrize("message", EDGE_TOKENS)
def test_long_token_is_never_clipped_without_the_expand_button(app, message):
    widget = _widget(message)
    try:
        app.processEvents()
        painted = _painted_height(widget)
        if painted <= widget.message_label.height() + 1:
            assert widget.expand_btn.isHidden()
            return
        assert widget.expand_btn.isVisible()
        widget._toggle_expanded()
        app.processEvents()
        assert widget.message_label.height() >= painted
        assert widget._message_clamped is False
    finally:
        widget.deleteLater()


def test_shorter_message_releases_the_extra_lines(app):
    widget = _widget("palabra " * 80)
    try:
        app.processEvents()
        tall = widget.message_label.height()
        assert tall > widget.message_label.fontMetrics().height()
        widget.set_message("Listo")
        app.processEvents()
        one_line = widget.message_label.fontMetrics().height()
        assert widget.message_label.height() == one_line
        assert widget.message_label.height() < tall
        assert widget.expand_btn.isHidden()
    finally:
        widget.deleteLater()
