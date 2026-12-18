# -*- coding: utf-8 -*-
"""La bandeja de notificaciones no apila avisos fuera de la pantalla.

El límite fijo de cinco tarjetas no miraba la altura de la pantalla: en un
equipo de 1366x768 la quinta quedaba por encima del borde superior y no se
podía leer (issue #136). Estas pruebas usan el manager real con avisos
persistentes y pantallas simuladas.
"""

from PyQt6.QtCore import QRect
from PyQt6.QtTest import QTest

from lib.notificationSystem import NotificationManager
from lib.notification_card import NotificationWidget


class _FakeScreen:
    def __init__(self, width, height):
        self._geometry = QRect(0, 0, width, height)

    def geometry(self):
        return self._geometry


def _use_screen(monkeypatch, width, height):
    from PyQt6.QtWidgets import QApplication

    screen = _FakeScreen(width, height)
    monkeypatch.setattr(
        QApplication, "primaryScreen", staticmethod(lambda: screen)
    )
    return screen


def _add(manager, index=0):
    return manager.notify(f"Aviso {index}", "Mensaje de prueba", duration=0)


class TestStackFitsScreen:
    def test_extra_notifications_wait_in_the_queue(self, _qt_app):
        manager = NotificationManager()
        try:
            shown = [_add(manager, index) for index in range(7)]
            visible = [item for item in shown if item is not None]
            assert 0 < len(visible) < 7
            assert len(manager.queue) == 7 - len(visible)
        finally:
            for notification in manager.notifications:
                notification.deleteLater()

    def test_no_visible_notification_crosses_the_top_margin(self, _qt_app):
        manager = NotificationManager()
        try:
            for index in range(7):
                _add(manager, index)
            assert manager.notifications
            for notification in manager.notifications:
                assert notification.pos().y() >= manager.TOP_MARGIN
        finally:
            for notification in manager.notifications:
                notification.deleteLater()

    def test_a_queued_notification_appears_when_one_is_closed(self, _qt_app):
        manager = NotificationManager()
        try:
            for index in range(7):
                _add(manager, index)
            visible = len(manager.notifications)
            queued = len(manager.queue)
            assert queued > 0

            manager._on_notification_closed(manager.notifications[0])
            QTest.qWait(250)

            assert len(manager.notifications) == visible
            assert len(manager.queue) == queued - 1
            for notification in manager.notifications:
                assert notification.pos().y() >= manager.TOP_MARGIN
        finally:
            for notification in manager.notifications:
                notification.deleteLater()

    def test_the_first_notification_shows_even_on_a_tiny_screen(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch, 400, 300)
        manager = NotificationManager()
        try:
            notification = _add(manager)
            assert notification is not None
            assert len(manager.notifications) == 1
            assert not manager.queue
        finally:
            for notification in manager.notifications:
                notification.deleteLater()

    def test_a_768_screen_keeps_every_visible_card_inside(self, _qt_app, monkeypatch):
        """El equipo del reporte usa 1366x768 (issue #136)."""
        _use_screen(monkeypatch, 1366, 768)
        manager = NotificationManager()
        try:
            for index in range(7):
                _add(manager, index)
            assert len(manager.notifications) < 5
            assert manager.queue
            for notification in manager.notifications:
                top = notification.pos().y()
                assert top >= manager.TOP_MARGIN
                card_bottom = top + notification.CARD_INSET + notification.card_height()
                assert card_bottom <= 768
        finally:
            for notification in manager.notifications:
                notification.deleteLater()

    def test_a_tall_screen_keeps_the_five_notification_limit(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch, 1366, 1080)
        manager = NotificationManager()
        try:
            for index in range(7):
                _add(manager, index)
            assert len(manager.notifications) == manager.MAX_NOTIFICATIONS
            assert len(manager.queue) == 2
        finally:
            for notification in manager.notifications:
                notification.deleteLater()



class TestExpandedCardKeepsTheStackInside:
    """Ampliar un aviso no puede empujar los demás fuera de la pantalla.

    La tarjeta ampliada se ancla por su borde inferior y crece hacia arriba. Con
    otros avisos encima, el crecimiento los empujaba por encima del borde
    superior y dejaban de poder leerse (issue #136). La bandeja limita el alto
    de cada tarjeta al hueco que queda libre en el área útil.
    """

    @staticmethod
    def _long_stack(manager, count=3):
        return [
            manager.notify(
                f"Aviso {index}", "Linea de error muy larga. " * 200, duration=0
            )
            for index in range(count)
        ]

    def test_expanding_the_lowest_card_keeps_the_others_visible(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch, 1366, 768)
        manager = NotificationManager()
        try:
            stack = self._long_stack(manager)
            assert all(stack)
            collapsed = [notification.card_height() for notification in stack]

            stack[0]._toggle_expanded()
            QTest.qWait(400)

            assert stack[0].card_height() > collapsed[0]
            for notification in manager.notifications:
                assert notification.pos().y() >= manager.TOP_MARGIN
        finally:
            for notification in manager.notifications:
                notification.deleteLater()

    def test_expanding_a_middle_card_keeps_the_upper_one_visible(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch, 1366, 768)
        manager = NotificationManager()
        try:
            stack = self._long_stack(manager)
            assert all(stack)

            stack[1]._toggle_expanded()
            QTest.qWait(400)

            assert stack[1].card_height() > NotificationWidget.CARD_HEIGHT
            for notification in manager.notifications:
                assert notification.pos().y() >= manager.TOP_MARGIN
        finally:
            for notification in manager.notifications:
                notification.deleteLater()

    def test_collapsing_restores_the_card_and_the_stack_fits(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch, 1366, 768)
        manager = NotificationManager()
        try:
            stack = self._long_stack(manager)
            assert all(stack)
            collapsed = stack[0].card_height()

            stack[0]._toggle_expanded()
            QTest.qWait(400)
            stack[0]._toggle_expanded()
            QTest.qWait(400)

            assert stack[0].card_height() == collapsed
            for notification in manager.notifications:
                assert notification.pos().y() >= manager.TOP_MARGIN
        finally:
            for notification in manager.notifications:
                notification.deleteLater()

    def test_a_single_expanded_card_still_uses_the_whole_work_area(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch, 1366, 768)
        manager = NotificationManager()
        try:
            notification = manager.notify(
                "Aviso", "Linea de error muy larga. " * 200, duration=0
            )
            notification._toggle_expanded()
            QTest.qWait(400)
            assert notification.card_height() > NotificationWidget.CARD_HEIGHT
            assert notification.pos().y() >= manager.TOP_MARGIN
        finally:
            for item in manager.notifications:
                item.deleteLater()

    def test_opening_another_card_collapses_the_previous_one(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch, 1366, 768)
        manager = NotificationManager()
        try:
            stack = self._long_stack(manager)
            assert all(stack)

            stack[0]._toggle_expanded()
            QTest.qWait(400)
            assert stack[0]._expanded

            stack[1]._toggle_expanded()
            QTest.qWait(400)

            assert stack[1]._expanded
            assert not stack[0]._expanded
            assert stack[1].card_height() > NotificationWidget.CARD_HEIGHT
            for notification in manager.notifications:
                assert notification.pos().y() >= manager.TOP_MARGIN
        finally:
            for notification in manager.notifications:
                notification.deleteLater()


class TestExpandingWithAFullTray:
    """Ampliar con la bandeja llena debe enseñar más texto, no menos.

    El límite de alto de cada tarjeta se calculaba sumando el alto de *ventana*
    de las demás (que incluye los márgenes transparentes de la sombra), así que
    con cuatro avisos en 1366x768 quedaba por debajo del alto mínimo de una
    tarjeta. Al ampliar, la tarjeta recortaba el mensaje a una línea: el botón
    «ampliar» escondía dos líneas en vez de mostrar el resto (issue #136).
    """

    @staticmethod
    def _long_stack(manager, count=4):
        return [
            manager.notify(
                f"Aviso {index}", "Linea de error muy larga. " * 200, duration=0
            )
            for index in range(count)
        ]

    def test_expanding_the_lowest_card_shows_more_lines(self, _qt_app, monkeypatch):
        _use_screen(monkeypatch, 1366, 768)
        manager = NotificationManager()
        try:
            stack = self._long_stack(manager)
            assert all(stack)
            assert len(manager.notifications) == 4
            bottom = max(manager.notifications, key=lambda item: item.pos().y())
            collapsed_lines = bottom.message_label.height()
            assert bottom.expand_btn.isVisible()

            bottom._toggle_expanded()
            QTest.qWait(400)

            assert bottom._expanded
            assert bottom.message_label.height() > collapsed_lines
        finally:
            for notification in manager.notifications:
                notification.deleteLater()

    def test_the_expanded_stack_still_fits_the_screen(self, _qt_app, monkeypatch):
        _use_screen(monkeypatch, 1366, 768)
        manager = NotificationManager()
        try:
            self._long_stack(manager)
            bottom = max(manager.notifications, key=lambda item: item.pos().y())

            bottom._toggle_expanded()
            QTest.qWait(400)

            for notification in manager.notifications:
                assert notification.pos().y() >= manager.TOP_MARGIN
                card_bottom = (
                    notification.pos().y()
                    + notification.CARD_INSET
                    + notification.card_height()
                )
                assert card_bottom <= 768
        finally:
            for notification in manager.notifications:
                notification.deleteLater()

    def test_a_limit_below_the_minimum_never_hides_the_collapsed_text(
        self, _qt_app
    ):
        from lib.notification_card import NotificationWidget

        widget = NotificationWidget(
            __import__(
                "lib.notification_types", fromlist=["NotificationData"]
            ).NotificationData(
                title="Aviso",
                message="Linea de error muy larga. " * 200,
                duration=0,
            )
        )
        try:
            collapsed = widget.message_label.height()
            widget.set_height_limit(NotificationWidget.CARD_HEIGHT)
            widget._toggle_expanded()
            assert widget.message_label.height() >= collapsed
        finally:
            widget.deleteLater()


class TestExpandedCardUsesTheFreedSpace:
    """El hueco que deja un cierre se aprovecha en el acto.

    El límite de alto se guardaba para el siguiente ajuste, así que un mensaje
    ampliado seguía recortado al tamaño antiguo después de cerrar otro aviso: el
    espacio liberado quedaba en blanco y el texto seguía sin poder leerse
    (issue #136).
    """

    @staticmethod
    def _stack(manager, count=4):
        return [
            manager.notify(
                f"Aviso {index}", "Linea de error muy larga. " * 200, duration=0
            )
            for index in range(count)
        ]

    def test_an_expanded_card_grows_when_another_one_closes(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch, 1366, 768)
        manager = NotificationManager()
        try:
            stack = self._stack(manager)
            assert all(stack)
            expanded = stack[-1]
            expanded._toggle_expanded()
            QTest.qWait(400)
            assert expanded._message_clamped
            clamped = expanded.message_label.height()

            manager.notifications[0].close_notification(force=True)
            QTest.qWait(600)

            assert expanded in manager.notifications
            assert expanded.message_label.height() > clamped
            for notification in manager.notifications:
                assert notification.pos().y() >= manager.TOP_MARGIN
        finally:
            manager.queue.clear()
            for notification in list(manager.notifications):
                manager.notifications.remove(notification)
                notification.close()
            QTest.qWait(50)

    def test_a_collapsed_card_keeps_its_height_when_another_one_closes(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch, 1366, 768)
        manager = NotificationManager()
        try:
            stack = self._stack(manager)
            assert all(stack)
            heights = [notification.card_height() for notification in stack]

            manager.notifications[0].close_notification(force=True)
            QTest.qWait(600)

            remaining = [
                notification for notification in stack[1:]
                if notification in manager.notifications
            ]
            assert remaining
            for notification, height in zip(remaining, heights[1:]):
                assert notification.card_height() == height
        finally:
            manager.queue.clear()
            for notification in list(manager.notifications):
                manager.notifications.remove(notification)
                notification.close()
            QTest.qWait(50)
