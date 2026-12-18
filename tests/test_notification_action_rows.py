# -*- coding: utf-8 -*-
"""R-9c3a7f21: los botones de acción conservan su etiqueta completa.

``QHBoxLayout`` reparte el ancho de la columna entre los botones y los encoge
por debajo de su tamaño mínimo, así que con dos o tres acciones largas el texto
se cortaba a media palabra («pi error co») sin puntos suspensivos ni tooltip.
Medido con la tarjeta real en offscreen, «Abrir carpeta de registros» necesita
167 px y recibía 69 (issue #136).
"""

import pytest

from lib.notification_types import NotificationAction, NotificationData

LONG_ACTIONS = [
    NotificationAction("Copiar el error completo", lambda: None, "primary"),
    NotificationAction("Abrir carpeta de registros", lambda: None),
    NotificationAction("Reintentar compilacion", lambda: None),
]


@pytest.fixture
def app():
    QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
    application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield application
    application.processEvents()


def _widget(message="Mensaje", actions=None):
    from lib.notification_card import NotificationWidget

    data = NotificationData(title="Aviso", message=message, actions=actions or [])
    return NotificationWidget(data)


def _action_buttons(widget):
    """Botones de acción, sin la «x» ni el de ampliar del borde derecho."""
    from PyQt6.QtWidgets import QPushButton

    controls = widget.expand_btn.parentWidget()
    return [
        button
        for button in widget.container.findChildren(QPushButton)
        if button.parentWidget() is not controls
    ]


def _top(button, widget):
    from PyQt6.QtCore import QPoint

    return button.mapTo(widget, QPoint(0, 0))


class TestActionLabelsAreNeverClipped:
    def test_every_action_keeps_the_width_its_text_needs(self, app):
        widget = _widget(actions=LONG_ACTIONS)
        try:
            widget.show()
            app.processEvents()
            buttons = _action_buttons(widget)
            assert len(buttons) == len(LONG_ACTIONS)
            for button, action in zip(buttons, LONG_ACTIONS):
                assert button.text() == action.text
                assert button.width() >= button.sizeHint().width()
                needed = (
                    button.fontMetrics().horizontalAdvance(action.text)
                    + 2 * widget.ACTION_PADDING_H
                )
                assert button.width() >= needed
        finally:
            widget.close()
            widget.deleteLater()

    def test_actions_that_do_not_fit_wrap_into_another_row(self, app):
        widget = _widget(actions=LONG_ACTIONS)
        try:
            widget.show()
            app.processEvents()
            rows = {_top(button, widget).y() for button in _action_buttons(widget)}
            assert len(rows) >= 2
        finally:
            widget.close()
            widget.deleteLater()

    def test_actions_on_the_same_row_fit_the_text_column(self, app):
        widget = _widget(actions=LONG_ACTIONS)
        try:
            widget.show()
            app.processEvents()
            by_row = {}
            for button in _action_buttons(widget):
                by_row.setdefault(_top(button, widget).y(), []).append(button)
            for row in by_row.values():
                width = sum(button.width() for button in row)
                width += widget.ACTION_SPACING * (len(row) - 1)
                assert width <= widget.TEXT_WIDTH_HOVERED
        finally:
            widget.close()
            widget.deleteLater()

    def test_short_actions_share_one_row(self, app):
        actions = [
            NotificationAction("Ejecutar", lambda: None, "primary"),
            NotificationAction("Ver en carpeta", lambda: None),
        ]
        widget = _widget(actions=actions)
        try:
            widget.show()
            app.processEvents()
            rows = {_top(button, widget).y() for button in _action_buttons(widget)}
            assert len(rows) == 1
            assert widget._actions_height == (
                widget.TEXT_SPACING + widget.ACTION_HEIGHT
            )
        finally:
            widget.close()
            widget.deleteLater()

    def test_action_wider_than_the_column_is_elided_with_the_full_tooltip(self, app):
        label = "Ver el registro completo de la compilacion con todos los detalles"
        widget = _widget(actions=[NotificationAction(label, lambda: None, "primary")])
        try:
            widget.show()
            app.processEvents()
            button = _action_buttons(widget)[0]
            assert button.width() == widget.TEXT_WIDTH_HOVERED
            assert button.text().endswith("…")
            assert button.toolTip() == label
        finally:
            widget.close()
            widget.deleteLater()


class TestWrappedActionsStayInsideTheCard:
    def _assert_inside(self, widget):
        card = widget._card_geometry()
        for button in _action_buttons(widget):
            top_left = _top(button, widget)
            assert top_left.x() >= card.left()
            assert top_left.x() + button.width() <= card.right() + 1
            assert top_left.y() + button.height() <= card.bottom() + 1

    def test_three_long_actions_fit_inside_the_card(self, app):
        widget = _widget(actions=LONG_ACTIONS)
        try:
            widget.show()
            app.processEvents()
            self._assert_inside(widget)
        finally:
            widget.close()
            widget.deleteLater()

    def test_expanding_a_long_message_keeps_the_actions_inside(self, app):
        widget = _widget("Texto muy largo. " * 60, actions=LONG_ACTIONS)
        try:
            widget.show()
            app.processEvents()
            widget._toggle_expanded()
            app.processEvents()
            assert widget._expanded
            self._assert_inside(widget)
            for button in _action_buttons(widget):
                assert button.width() >= button.sizeHint().width()
        finally:
            widget.close()
            widget.deleteLater()
