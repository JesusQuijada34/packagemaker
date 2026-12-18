# -*- coding: utf-8 -*-
"""R-8c1d4a72: la tarjeta de avisos no interpreta su texto como HTML.

``QLabel`` usa ``Qt.TextFormat.AutoText`` por defecto: un mensaje con etiquetas
(``<br>``, ``<b>``, ``<p>``) se pintaba como HTML. La medición, en cambio, leía
el texto literal, así que el alto calculado no cubría las líneas que añadía el
HTML y la tarjeta las recortaba sin puntos suspensivos ni botón de ampliar. Un
log de build o un traceback puede contener esas etiquetas.
"""

import pytest

from lib.notification_types import NotificationData


@pytest.fixture
def app():
    QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
    application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield application
    application.processEvents()


def _widget(message, title="Aviso"):
    from lib.notification_card import NotificationWidget

    widget = NotificationWidget(
        NotificationData(title=title, message=message)
    )
    widget.show()
    return widget


def _assert_height_covers_the_text(widget):
    from lib.notification_card import NotificationWidget

    label = widget.message_label
    assert label.height() >= label.heightForWidth(NotificationWidget.TEXT_WIDTH_HOVERED)
    assert widget._message_clamped is False


class TestLabelsArePlainText:
    def test_title_and_message_use_plain_text(self, app):
        from PyQt6.QtCore import Qt

        widget = _widget("Proyecto creado")
        try:
            app.processEvents()
            assert widget.title_label.textFormat() == Qt.TextFormat.PlainText
            assert widget.message_label.textFormat() == Qt.TextFormat.PlainText
        finally:
            widget.deleteLater()

    def test_html_tags_are_shown_literally(self, app):
        widget = _widget("Build falló: <b>error</b> en <module>")
        try:
            app.processEvents()
            assert "<b>error</b>" in widget.message_label.text()
            _assert_height_covers_the_text(widget)
        finally:
            widget.deleteLater()

    def test_title_with_tags_is_not_parsed(self, app):
        widget = _widget("Detalle", title="<b>Error</b> de build")
        try:
            app.processEvents()
            assert "<b>Error</b>" in widget.title_label.text()
        finally:
            widget.deleteLater()


class TestHtmlBreaksDoNotClipTheMessage:
    def test_line_breaks_do_not_add_unmeasured_lines(self, app):
        widget = _widget("linea1<br>linea2<br>linea3<br>linea4<br>linea5")
        try:
            app.processEvents()
            # Sin el formato plano, la etiqueta necesitaba 70 px (cinco líneas)
            # y la tarjeta fijaba 28 px: se perdían tres líneas y no aparecía
            # el botón de ampliar porque la medición veía una sola.
            assert widget.message_label.heightForWidth(
                widget.TEXT_WIDTH_HOVERED
            ) == widget.message_label.height()
            _assert_height_covers_the_text(widget)
        finally:
            widget.deleteLater()

    def test_paragraph_tags_do_not_add_unmeasured_lines(self, app):
        widget = _widget("<p>parrafo uno</p><p>parrafo dos</p>")
        try:
            app.processEvents()
            assert "<p>" in widget.message_label.text()
            _assert_height_covers_the_text(widget)
        finally:
            widget.deleteLater()
