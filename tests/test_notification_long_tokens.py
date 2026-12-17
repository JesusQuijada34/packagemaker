# -*- coding: utf-8 -*-
"""R-8d4a1f63: la tarjeta parte las rutas, hashes y URLs que no caben.

``QLabel`` con ``setWordWrap`` sólo parte por espacios, así que un token más
ancho que la columna de texto —una ruta de Windows, un SHA-256, una URL de
descarga— se dibujaba en una sola línea que salía de la tarjeta. La medición
contaba esa misma línea, así que tampoco aparecía el botón de ampliar: el texto
se perdía sin puntos suspensivos y sin forma de leerlo (issue #136).
"""

import pytest

from lib.notification_types import NotificationData

URL = "Descarga: https://ejemplo.com/" + "a" * 180
WINDOWS_PATH = (
    "C:/Users/usuario/AppData/Local/Programs/Python/Python314/Lib/"
    "site-packages/influent/packagemaker/lib/blindcubeEngine/iflapp_format.py"
)
HASH = "SHA-256: " + "b" * 128
SHORT = "Proyecto creado correctamente"


@pytest.fixture
def app():
    QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
    application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield application
    application.processEvents()


def _widget(message, title="Aviso"):
    from lib.notification_card import NotificationWidget

    widget = NotificationWidget(NotificationData(title=title, message=message))
    widget.show()
    return widget


def _widest_line(widget) -> float:
    """Ancho de la línea más ancha que dibujaría la etiqueta."""
    from PyQt6.QtGui import QTextLayout, QTextOption

    layout = QTextLayout(widget.message_label.text(), widget.message_label.font())
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapMode.WordWrap)
    layout.setTextOption(option)
    layout.beginLayout()
    widest = 0.0
    while True:
        line = layout.createLine()
        if not line.isValid():
            break
        line.setLineWidth(widget.TEXT_WIDTH)
        widest = max(widest, line.naturalTextWidth())
    layout.endLayout()
    return widest


class TestLongTokensWrapInsideTheCard:
    @pytest.mark.parametrize("message", [URL, WINDOWS_PATH, HASH])
    def test_no_line_is_wider_than_the_text_column(self, app, message):
        from lib.notification_card import NotificationWidget

        widget = _widget(message)
        try:
            app.processEvents()
            assert NotificationWidget.BREAK_HINT in widget.message_label.text()
            assert _widest_line(widget) <= NotificationWidget.TEXT_WIDTH + 1
        finally:
            widget.deleteLater()

    @pytest.mark.parametrize("message", [URL, WINDOWS_PATH, HASH])
    def test_measurement_counts_the_wrapped_lines(self, app, message):
        """La medición y la etiqueta deben coincidir en el alto necesario."""
        widget = _widget(message)
        try:
            app.processEvents()
            needed = widget.message_label.heightForWidth(widget.TEXT_WIDTH)
            assert widget._message_full_height >= needed
            assert widget._message_full_height > widget._collapsed_height
            assert widget.expand_btn.isVisible()
        finally:
            widget.deleteLater()

    def test_expanding_shows_every_wrapped_line(self, app):
        widget = _widget(URL)
        try:
            app.processEvents()
            widget._toggle_expanded()
            app.processEvents()
            assert widget.message_label.height() >= (
                widget.message_label.heightForWidth(widget.TEXT_WIDTH)
            )
        finally:
            widget.deleteLater()

    @pytest.mark.parametrize("message", [URL, WINDOWS_PATH, HASH])
    def test_the_raw_message_is_kept_for_the_copy_action(self, app, message):
        """El corte es sólo de pintado: copiar el error devuelve el texto real."""
        from lib.notification_card import NotificationWidget

        widget = _widget(message)
        try:
            assert widget.data.message == message
            assert NotificationWidget.BREAK_HINT not in widget.data.message
        finally:
            widget.deleteLater()


class TestShortMessagesKeepTheirText:
    def test_plain_message_has_no_break_hints(self, app):
        widget = _widget(SHORT)
        try:
            app.processEvents()
            assert widget.message_label.text() == SHORT
            assert widget._display_message == SHORT
        finally:
            widget.deleteLater()

    def test_updating_the_message_breaks_a_new_long_token(self, app):
        from lib.notification_card import NotificationWidget

        widget = NotificationWidget(
            NotificationData(
                title="Compilando",
                message="Preparando el entorno...",
                show_progress=True,
            )
        )
        widget.show()
        try:
            widget.set_message(WINDOWS_PATH)
            app.processEvents()
            assert NotificationWidget.BREAK_HINT in widget.message_label.text()
            assert widget.data.message == WINDOWS_PATH
            assert _widest_line(widget) <= NotificationWidget.TEXT_WIDTH + 1
            assert widget._message_full_height > widget._collapsed_height
        finally:
            widget.deleteLater()
