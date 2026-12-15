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


class TestLongTitle:
    """Un título que no cabe se recorta con puntos suspensivos (#136)."""

    def _long_title_widget(self):
        from lib.notification_card import NotificationWidget
        from lib.notification_types import NotificationData

        return NotificationWidget(
            NotificationData(
                title="Error al compilar el proyecto MiAplicacion",
                message="Fallo al compilar: falta el compilador.",
                notification_type="error",
            )
        )

    def test_long_title_is_elided_without_cutting_a_word(self, app):
        from PyQt6.QtGui import QFontMetrics

        widget = self._long_title_widget()
        try:
            widget.show()
            app.processEvents()
            shown = widget.title_label.text()
            assert shown != widget.data.title
            assert shown.endswith("…")
            metrics = QFontMetrics(widget.title_label.font())
            assert metrics.horizontalAdvance(shown) <= widget.TEXT_WIDTH
            assert widget.title_label.toolTip() == widget.data.title
        finally:
            widget.close()
            widget.deleteLater()

    def test_short_title_is_kept_whole_and_has_no_tooltip(self, app):
        widget = _widget("Mensaje")
        try:
            widget.show()
            app.processEvents()
            assert widget.title_label.text() == "Aviso"
            assert widget.title_label.toolTip() == ""
        finally:
            widget.close()
            widget.deleteLater()

    def test_set_title_elides_the_new_text(self, app):
        widget = _widget("Mensaje")
        try:
            widget.show()
            app.processEvents()
            widget.set_title("Un título nuevo mucho más largo que el anterior")
            assert widget.title_label.text().endswith("…")
            assert widget.title_label.toolTip() == widget.data.title
        finally:
            widget.close()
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


class TestActionButtons:
    """Pulsar una acción del aviso es una orden explícita, como la «x» (#136)."""

    def _action_button(self, widget, text):
        return next(
            button
            for button in widget.container.findChildren(type(widget.expand_btn))
            if button.text() == text
        )

    def test_action_closes_even_with_the_pointer_over_the_card(self, app):
        calls = []
        widget = _widget(
            "El build falló",
            actions=[
                NotificationAction("Ver logs", lambda: calls.append(True), "primary")
            ],
        )
        try:
            widget.show()
            app.processEvents()
            widget.is_hovered = True
            widget._handle_action(widget.data.actions[0])
            assert calls == [True]
            assert widget._closing
        finally:
            widget.close()
            widget.deleteLater()

    def test_clicking_the_action_button_closes_the_card(self, app):
        calls = []
        widget = _widget(
            "Error copiado",
            actions=[NotificationAction("Copiar error", lambda: calls.append(True))],
        )
        try:
            widget.show()
            app.processEvents()
            widget.is_hovered = True
            self._action_button(widget, "Copiar error").click()
            app.processEvents()
            assert calls == [True]
            assert widget._closing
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


class _FakeScreen:
    def __init__(self, width, height):
        from PyQt6.QtCore import QRect

        self._geometry = QRect(0, 0, width, height)

    def geometry(self):
        return self._geometry

    def availableGeometry(self):  # noqa: N802 (API Qt)
        return self._geometry


def _use_screen(monkeypatch, width, height):
    from PyQt6.QtWidgets import QApplication

    monkeypatch.setattr(
        QApplication, "primaryScreen", staticmethod(lambda: _FakeScreen(width, height))
    )


def _traceback_message(lines=50):
    frames = "\n".join(
        f'  File "C:/PackageMaker/lib/modulo_{index}.py", line {index * 7}, '
        "in funcion_larga"
        for index in range(lines)
    )
    return (
        "Traceback (most recent call last):\n"
        + frames
        + "\nRuntimeError: el compilador no pudo generar el binario"
    )


class TestHeaderLineFollowsTheTitleFont:
    """Issue #136: con otra tipografía la descripción sigue al pie del icono.

    El alto de la línea de cabecera no puede ser una constante: en equipos cuya
    fuente de interfaz es más alta que el icono, el título ocupaba una línea
    mayor y la descripción se despegaba del borde inferior del icono.
    """

    @staticmethod
    def _card_with_title_pixel_size(monkeypatch, pixel_size):
        from lib.notification_card import NotificationWidget

        original = NotificationWidget._ui_font

        def _font(self, size, weight=None):
            font = original(self, size, weight)
            if size == NotificationWidget.TITLE_PIXEL_SIZE:
                font.setPixelSize(pixel_size)
            return font

        monkeypatch.setattr(NotificationWidget, "_ui_font", _font)
        return _widget("Mensaje de prueba")

    @staticmethod
    def _positions(widget, app):
        from PyQt6.QtCore import QPoint

        widget.show()
        app.processEvents()
        icon = widget.icon_label.mapTo(widget.container, QPoint(0, 0))
        title = widget.title_label.mapTo(widget.container, QPoint(0, 0))
        message = widget.message_label.mapTo(widget.container, QPoint(0, 0))
        return icon, title, message

    def test_default_font_keeps_the_icon_line(self, app):
        from lib.notification_card import NotificationWidget

        widget = _widget("Mensaje de prueba")
        try:
            icon, title, message = self._positions(widget, app)
            line = getattr(widget, "_header_line_height", NotificationWidget.ICON_SIZE)
            assert line == NotificationWidget.ICON_SIZE
            assert title.y() == icon.y()
            assert message.y() == icon.y() + NotificationWidget.ICON_SIZE
        finally:
            widget.close()
            widget.deleteLater()

    def test_taller_title_font_grows_the_line_and_keeps_the_invariant(
        self, app, monkeypatch
    ):
        from lib.notification_card import NotificationWidget

        widget = self._card_with_title_pixel_size(monkeypatch, 26)
        try:
            icon, title, message = self._positions(widget, app)
            icon_height = widget.icon_label.height()
            assert icon_height > NotificationWidget.ICON_SIZE
            assert title.y() == icon.y()
            assert message.y() == icon.y() + icon_height
            assert widget.title_label.height() >= widget.title_label.fontMetrics().height()
        finally:
            widget.close()
            widget.deleteLater()

    @pytest.mark.parametrize("pixel_size", [26, 34, 40])
    def test_description_starts_at_the_drawn_icon_bottom(
        self, app, monkeypatch, pixel_size
    ):
        """La descripción no se separa del icono cuando la fuente crece (#136).

        El icono se apoya en el borde inferior de la línea: centrado, con una
        fuente más alta que el icono quedaba un hueco que crecía con la
        tipografía del equipo y el texto parecía descolgado.
        """
        from PyQt6.QtCore import Qt

        widget = self._card_with_title_pixel_size(monkeypatch, pixel_size)
        try:
            icon, title, message = self._positions(widget, app)
            assert widget.icon_label.alignment() & Qt.AlignmentFlag.AlignBottom
            assert widget.title_label.alignment() & Qt.AlignmentFlag.AlignBottom
            # Con alineación inferior el icono dibujado termina en el borde de
            # su caja, que es justo donde empieza la descripción.
            assert message.y() == icon.y() + widget.icon_label.height()
            assert (
                message.y()
                == title.y() + widget.title_label.height() + widget.TEXT_SPACING
            )
        finally:
            widget.close()
            widget.deleteLater()

    @pytest.mark.parametrize("pixel_size", [26, 40])
    def test_badge_stays_inside_the_icon_box_with_a_taller_font(
        self, app, monkeypatch, pixel_size
    ):
        from PyQt6.QtGui import QPixmap

        from lib.notification_card import NotificationWidget

        monkeypatch.setattr(
            NotificationWidget, "_app_icon_pixmap", lambda self: QPixmap(32, 32)
        )
        widget = self._card_with_title_pixel_size(monkeypatch, pixel_size)
        try:
            widget.show()
            app.processEvents()
            badge = widget.type_badge
            assert badge is not None
            assert badge.y() + badge.height() <= widget.icon_label.height()
            assert badge.x() + badge.width() <= widget.icon_label.width()
        finally:
            widget.close()
            widget.deleteLater()


class TestExpandedCardFitsScreen:
    """Issue #136: expandir un mensaje largo no puede sacar la tarjeta de pantalla."""

    def test_expanded_card_is_clamped_to_the_work_area(self, app, monkeypatch):
        _use_screen(monkeypatch, 1366, 768)
        widget = _widget(_traceback_message(), duration=0)
        try:
            collapsed = widget.card_height()
            widget._toggle_expanded()
            assert widget._expanded
            assert widget._message_clamped
            assert widget.message_label.height() > widget._collapsed_height
            assert widget.card_height() > collapsed
            assert widget.card_height() <= widget._max_card_height()
            assert widget.height() <= 768
        finally:
            widget.deleteLater()

    def test_expanded_card_stays_below_the_top_margin_in_the_tray(self, app, monkeypatch):
        from PyQt6.QtTest import QTest

        from lib.notificationSystem import NotificationManager

        _use_screen(monkeypatch, 1366, 768)
        manager = NotificationManager()
        notification = manager.notify(
            "Build fallido", _traceback_message(), "error", duration=0
        )
        try:
            notification._toggle_expanded()
            QTest.qWait(400)
            assert notification._message_clamped
            assert notification.pos().y() >= manager.TOP_MARGIN
            assert (
                notification.pos().y()
                + notification.CARD_INSET
                + notification.card_height()
                <= 768
            )
        finally:
            notification.deleteLater()
            manager.deleteLater()

    def test_collapsing_after_a_clamped_expansion_restores_the_short_card(
        self, app, monkeypatch
    ):
        _use_screen(monkeypatch, 1366, 768)
        widget = _widget(_traceback_message(), duration=0)
        try:
            collapsed_card = widget.card_height()
            collapsed_text = widget.message_label.height()
            widget._toggle_expanded()
            assert widget.message_label.height() > collapsed_text
            widget._toggle_expanded()
            assert not widget._expanded
            assert widget.message_label.height() == collapsed_text
            assert widget.card_height() == collapsed_card
        finally:
            widget.deleteLater()

    def test_short_message_is_not_clamped(self, app, monkeypatch):
        _use_screen(monkeypatch, 1366, 768)
        widget = _widget("Proyecto creado")
        try:
            assert not widget._message_clamped
            assert widget.message_label.height() < widget._max_card_height()
        finally:
            widget.deleteLater()

