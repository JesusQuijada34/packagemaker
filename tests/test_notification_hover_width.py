# -*- coding: utf-8 -*-
"""R-4b7c1e92: la tarjeta mide el texto con la columna del hover.

Con el puntero encima, el contenedor se contrae ``HOVER_INSET`` por lado y el
layout se recoloca dentro: la columna de texto pierde 4 px. El alto del mensaje
y la elisión del título se calculaban con el ancho de la tarjeta completa, así
que una línea que cabía en 224 px pero no en 220 se partía al pasar el ratón y
la tarjeta la recortaba sin puntos suspensivos ni botón de ampliar.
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


def _hover(widget, app):
    """Deja el contenedor en la geometría que Qt aplica con el puntero encima."""
    widget.is_hovered = True
    widget.container.setGeometry(widget._hovered_geometry())
    app.processEvents()


def _needed_height(widget):
    from PyQt6.QtCore import QRect, Qt
    from PyQt6.QtGui import QFontMetrics

    metrics = QFontMetrics(widget.message_label.font())
    return metrics.boundingRect(
        QRect(0, 0, widget.message_label.width(), 10000),
        int(Qt.TextFlag.TextWordWrap),
        widget._display_message,
    ).height()


#: Mensaje medido: necesita 42 px (tres líneas) con la columna completa y 56 px
#: (cuatro) con la del hover. Antes de la corrección la tarjeta fijaba 42 px,
#: ocultaba la cuarta línea y no mostraba el botón de ampliar.
_THREE_OR_FOUR_LINES = (
    "aaa aaaaaaaaaaaa aaaaaaaaaaaaaa aaaaaaaaaaaaaaaaaaaaaaaaaaaaa "
    "aaaa aaaaaaaaaaaaaaaaaa"
)

#: Título cuya elisión con el ancho completo mide 223 px: con la columna del
#: hover (220 px) los puntos suspensivos se cortaban contra el borde.
_TITLE_ELIDED_AT_223 = (
    "Actualización del paquete disponible para instalar ahora mismo"
)


class TestHoveredColumn:
    def test_the_measured_column_is_the_narrowest_one(self, app):
        from lib.notification_card import NotificationWidget

        widget = _widget("Proyecto creado")
        try:
            app.processEvents()
            assert widget.message_label.width() == NotificationWidget.TEXT_WIDTH
            _hover(widget, app)
            assert widget.message_label.width() == (
                NotificationWidget.TEXT_WIDTH_HOVERED
            )
            assert widget.title_label.width() == (
                NotificationWidget.TEXT_WIDTH_HOVERED
            )
        finally:
            widget.deleteLater()

    def test_message_height_covers_the_hovered_column(self, app):
        widget = _widget(_THREE_OR_FOUR_LINES)
        try:
            app.processEvents()
            _hover(widget, app)
            assert widget._message_full_height >= _needed_height(widget)
        finally:
            widget.deleteLater()

    def test_the_line_only_the_hover_hides_is_readable(self, app):
        widget = _widget(_THREE_OR_FOUR_LINES)
        try:
            app.processEvents()
            _hover(widget, app)
            assert widget.expand_btn.isVisible()
            widget._toggle_expanded()
            app.processEvents()
            assert not widget._message_clamped
            assert widget.message_label.height() >= _needed_height(widget)
        finally:
            widget.deleteLater()

    def test_elided_title_fits_the_hovered_label(self, app):
        from PyQt6.QtGui import QFontMetrics

        widget = _widget("Proyecto creado", title=_TITLE_ELIDED_AT_223)
        try:
            app.processEvents()
            _hover(widget, app)
            metrics = QFontMetrics(widget.title_label.font())
            shown = widget.title_label.text()
            assert shown.endswith("…")
            assert metrics.horizontalAdvance(shown) <= widget.title_label.width()
        finally:
            widget.deleteLater()

    def test_measurement_never_undershoots_the_hovered_wrap(self, app):
        words = ("de", "la", "que", "a", "en", "un", "se", "no", "es")
        widget = _widget("Proyecto creado")
        try:
            app.processEvents()
            _hover(widget, app)
            for word in words:
                for count in range(2, 40):
                    widget.set_message(" ".join([word] * count))
                    measured, _ = widget._measure_message()
                    assert measured >= _needed_height(widget), (word, count)
        finally:
            widget.deleteLater()
