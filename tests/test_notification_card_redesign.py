# -*- coding: utf-8 -*-
"""Issue #59: tarjeta de notificación rediseñada y apilado con altura real."""

import pytest

from lib.notification_types import NotificationAction, NotificationData


@pytest.fixture
def app():
    QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
    application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield application
    application.processEvents()


def _widget(message, **kwargs):
    from lib.notification_card import NotificationWidget

    data = NotificationData(title="Aviso", message=message, **kwargs)
    return NotificationWidget(data)


class TestCollapsedHeight:
    def test_short_message_keeps_the_minimum_card(self, app):
        from lib.notification_card import NotificationWidget

        widget = _widget("Proyecto creado")
        try:
            assert widget.expand_btn.isHidden()
            assert widget.card_height() == NotificationWidget.CARD_HEIGHT
            assert widget.height() == NotificationWidget.WINDOW_HEIGHT
        finally:
            widget.deleteLater()

    def test_long_message_is_capped_to_three_lines(self, app):
        from PyQt6.QtGui import QFontMetrics

        widget = _widget("Texto muy largo. " * 60)
        try:
            metrics = QFontMetrics(widget.message_label.font())
            assert not widget.expand_btn.isHidden()
            assert widget.message_label.height() <= metrics.lineSpacing() * 3 + 1
            assert widget.card_height() >= widget.message_label.height()
        finally:
            widget.deleteLater()


class TestExpansion:
    def test_expand_shows_the_full_text_and_collapses_back(self, app):
        widget = _widget("Texto muy largo. " * 60)
        try:
            collapsed_card = widget.card_height()
            collapsed_text = widget.message_label.height()
            emitted = []
            widget.resized.connect(lambda: emitted.append(True))

            widget._toggle_expanded()
            assert widget._expanded
            assert widget.message_label.height() > collapsed_text
            assert widget.card_height() > collapsed_card
            assert emitted

            widget._toggle_expanded()
            assert not widget._expanded
            assert widget.message_label.height() == collapsed_text
            assert widget.card_height() == collapsed_card
        finally:
            widget.deleteLater()

    def test_expanding_keeps_the_bottom_edge_anchored(self, app):
        """Al expandir, la tarjeta sube en vez de salirse por abajo (#132)."""
        widget = _widget("Texto muy largo. " * 60)
        try:
            widget.move(500, 300)
            widget.show()
            app.processEvents()
            bottom = widget.y() + widget.height()
            widget._toggle_expanded()
            assert widget.y() < 300
            assert widget.y() + widget.height() == bottom
        finally:
            widget.close()
            widget.deleteLater()

    def test_expanded_window_still_contains_card_and_shadow(self, app):
        from lib.notification_card import NotificationWidget

        widget = _widget("Texto muy largo. " * 60)
        try:
            widget._toggle_expanded()
            geometry = widget._card_geometry()
            shadow = NotificationWidget.SHADOW_BLUR_HOVER
            assert geometry.left() >= 0
            assert geometry.top() >= 0
            assert geometry.right() + shadow <= widget.width()
            assert (
                geometry.bottom()
                + NotificationWidget.SHADOW_Y_OFFSET_HOVER
                + shadow
                <= widget.height()
            )
        finally:
            widget.deleteLater()


class TestLayout:
    def test_title_shares_the_icon_line_and_message_starts_at_its_bottom(self, app):
        """Icono y título en la misma línea; descripción al pie del icono (#136)."""
        from PyQt6.QtCore import QPoint

        widget = _widget("Mensaje de prueba")
        try:
            widget.show()
            app.processEvents()
            icon = widget.icon_label.mapTo(widget.container, QPoint(0, 0))
            title = widget.title_label.mapTo(widget.container, QPoint(0, 0))
            message = widget.message_label.mapTo(widget.container, QPoint(0, 0))
            assert title.y() == icon.y()
            assert message.y() == icon.y() + widget.ICON_SIZE
        finally:
            widget.close()
            widget.deleteLater()

    def test_actions_sit_below_the_message(self, app):
        from PyQt6.QtCore import QPoint

        widget = _widget(
            "Mensaje con acción",
            actions=[NotificationAction("Abrir", lambda: None, "primary")],
        )
        try:
            widget.show()
            app.processEvents()
            button = widget.container.findChildren(
                type(widget.expand_btn)
            )[0]
            for candidate in widget.container.findChildren(type(widget.expand_btn)):
                if candidate.text() == "Abrir":
                    button = candidate
                    break
            message = widget.message_label.mapTo(widget.container, QPoint(0, 0))
            action = button.mapTo(widget.container, QPoint(0, 0))
            assert action.y() >= message.y() + widget.message_label.height()
        finally:
            widget.close()
            widget.deleteLater()

    def test_white_layer_and_short_side_bar(self, app):
        widget = _widget("Mensaje")
        try:
            stylesheet = widget.container.styleSheet()
            assert "rgba(255, 255, 255, 0.88)" in stylesheet
            assert "border-left" not in stylesheet
            assert widget.accent_bar.height() == widget.ACCENT_BAR_HEIGHT
            assert "border-radius: 2px" in widget.accent_bar.styleSheet()
        finally:
            widget.deleteLater()


class TestCloseButton:
    def test_close_button_closes_even_with_the_pointer_over_the_card(self, app):
        """La «x» obedece al instante; antes esperaba a que saliera el ratón."""
        widget = _widget("Mensaje")
        try:
            widget.show()
            app.processEvents()
            widget.is_hovered = True
            widget.close_notification(force=True)
            assert widget._closing
        finally:
            widget.close()
            widget.deleteLater()

    def test_automatic_close_still_waits_while_hovered(self, app):
        widget = _widget("Mensaje")
        try:
            widget.show()
            app.processEvents()
            widget.is_hovered = True
            widget.close_notification()
            assert not getattr(widget, "_closing", False)
        finally:
            widget.close()
            widget.deleteLater()


class TestManagerStacking:
    def test_stacking_uses_each_window_height(self, app):
        from lib.notificationSystem import NotificationManager

        manager = NotificationManager()
        first = _widget("Texto muy largo. " * 60)
        second = _widget("Corto")
        try:
            base = manager._calculate_position(
                0, card_height=first.card_height(), preceding=[]
            )
            above = manager._calculate_position(
                1, card_height=second.card_height(), preceding=[first]
            )
            assert base.y() - (above.y() + second.height()) == manager.NOTIFICATION_SPACING
        finally:
            first.deleteLater()
            second.deleteLater()
            manager.deleteLater()
