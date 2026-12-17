# -*- coding: utf-8 -*-
"""R-4a9c2e71: la tarjeta mide el texto con el ancho real de su columna.

El contenedor lleva un borde de 1 px por lado en el QSS, así que el layout vive
dentro de un ``contentsRect`` 2 px más estrecho que ``CARD_WIDTH``. Al medir el
mensaje y al abreviar el título se usaba un ancho 2 px mayor que el de la
etiqueta: una línea que necesitaba entre 225 y 226 px se partía en la etiqueta
pero no en la medición, y la tarjeta fijaba un alto de una línea menos. La línea
sobrante desaparecía sin puntos suspensivos y sin botón de ampliar.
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


#: Palabras cortas: con muchas repeticiones el salto de línea cae justo en la
#: franja de 2 px que separaba el ancho medido del ancho real.
_WORDS = ("de", "la", "que", "a", "en", "un", "se", "no", "es")


class TestMeasuredWidthMatchesTheLabel:
    def test_text_columns_have_the_measured_width(self, app):
        from lib.notification_card import NotificationWidget

        widget = _widget("Proyecto creado")
        try:
            app.processEvents()
            assert widget.message_label.width() == NotificationWidget.TEXT_WIDTH
            assert widget.title_label.width() == NotificationWidget.TEXT_WIDTH
        finally:
            widget.deleteLater()

    def test_measurement_never_undershoots_the_label_wrap(self, app):
        from PyQt6.QtCore import QRect, Qt
        from PyQt6.QtGui import QFontMetrics

        widget = _widget("Proyecto creado")
        try:
            app.processEvents()
            metrics = QFontMetrics(widget.message_label.font())
            width = widget.message_label.width()
            for word in _WORDS:
                for count in range(2, 40):
                    message = " ".join([word] * count)
                    widget.set_message(message)
                    measured, _ = widget._measure_message()
                    needed = metrics.boundingRect(
                        QRect(0, 0, width, 10000),
                        int(Qt.TextFlag.TextWordWrap),
                        message,
                    ).height()
                    assert measured >= needed, (word, count)
        finally:
            widget.deleteLater()

    def test_the_extra_line_is_visible(self, app):
        """El caso medido: 12 «un» necesitan dos líneas en el ancho real."""
        widget = _widget(" ".join(["un"] * 12))
        try:
            app.processEvents()
            assert widget.message_label.height() >= 2 * widget.message_label.fontMetrics().lineSpacing()
            assert not widget._message_clamped
        finally:
            widget.deleteLater()

    def test_elided_title_fits_the_title_label(self, app):
        from PyQt6.QtGui import QFontMetrics

        title = "Actualización del paquete disponible para instalar ahora mismo"
        widget = _widget("Proyecto creado", title=title)
        try:
            app.processEvents()
            metrics = QFontMetrics(widget.title_label.font())
            shown = widget.title_label.text()
            assert shown != title
            assert shown.endswith("…")
            assert metrics.horizontalAdvance(shown) <= widget.title_label.width()
        finally:
            widget.deleteLater()
