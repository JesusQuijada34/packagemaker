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


def _needed_height(widget):
    from lib.notification_card import NotificationWidget

    return widget.message_label.heightForWidth(
        NotificationWidget.TEXT_WIDTH_HOVERED
    )


@pytest.mark.parametrize("message", UNDER_MEASURED)
def test_measured_height_covers_what_the_label_paints(app, message):
    widget = _widget(message)
    try:
        app.processEvents()
        full, collapsed = widget._measure_message()
        assert full >= _needed_height(widget)
        assert collapsed >= min(full, widget.message_label.fontMetrics().lineSpacing())
    finally:
        widget.deleteLater()


def test_overflowing_message_offers_the_expand_button(app):
    widget = _widget(UNDER_MEASURED[0])
    try:
        app.processEvents()
        assert _needed_height(widget) > widget.message_label.height()
        assert widget.expand_btn.isVisible()
    finally:
        widget.deleteLater()


def test_expanding_shows_every_line(app):
    widget = _widget(UNDER_MEASURED[0])
    try:
        app.processEvents()
        widget._toggle_expanded()
        app.processEvents()
        assert widget.message_label.height() >= _needed_height(widget)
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
