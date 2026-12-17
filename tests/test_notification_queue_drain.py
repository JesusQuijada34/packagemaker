# -*- coding: utf-8 -*-
"""La cola de avisos se reanuda cuando vuelve a haber sitio (issue #136).

Ampliar un aviso puede negarle el hueco al siguiente, que espera en ``queue``.
Al contraerlo el sitio vuelve, pero nadie programaba el drenaje: el aviso no
aparecía hasta que se cerrara otro o llegara uno nuevo. Medido con el manager
real en una pantalla simulada de 1366x768, tras plegar el aviso ampliado la
cola seguía con un aviso que ya cabía.

Estas pruebas usan el manager real y una pantalla simulada: no hay mocks del
código bajo prueba.
"""

from PyQt6.QtCore import QRect
from PyQt6.QtTest import QTest

from lib.notificationSystem import NotificationManager

_LONG_MESSAGE = "linea de mensaje larga " * 400


class _FakeScreen:
    def __init__(self, width, height):
        self._geometry = QRect(0, 0, width, height)

    def geometry(self):
        return self._geometry

    def availableGeometry(self):
        return self._geometry


def _use_screen(monkeypatch, width=1366, height=768):
    from PyQt6.QtWidgets import QApplication

    screen = _FakeScreen(width, height)
    monkeypatch.setattr(
        QApplication, "primaryScreen", staticmethod(lambda: screen)
    )
    return screen


def _visible_titles(manager):
    return [item.data.title for item in manager.notifications]


def _queued_titles(manager):
    return [entry.title for entry in manager.queue]


def _discard(manager):
    for notification in manager.notifications:
        notification.deleteLater()
    manager.notifications.clear()
    manager.queue.clear()


class TestQueueResumesWhenRoomFrees:
    def test_collapsing_an_expanded_card_shows_the_queued_one(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch)
        manager = NotificationManager()
        try:
            manager.notify("Aviso A", "Mensaje corto", duration=0)
            expanded = manager.notify("Aviso B", _LONG_MESSAGE, duration=0)
            QTest.qWait(150)
            expanded._toggle_expanded()
            QTest.qWait(150)

            blocked = manager.notify("Aviso C", "Mensaje corto", duration=0)
            assert blocked is None
            assert _queued_titles(manager) == ["Aviso C"]

            expanded._toggle_expanded()
            QTest.qWait(250)

            assert _visible_titles(manager) == ["Aviso A", "Aviso B", "Aviso C"]
            assert not manager.queue
        finally:
            _discard(manager)

    def test_a_freed_gap_that_fits_two_avisos_drains_both(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch)
        manager = NotificationManager()
        try:
            manager.notify("Aviso A", "Mensaje corto", duration=0)
            expanded = manager.notify("Aviso B", _LONG_MESSAGE, duration=0)
            QTest.qWait(150)
            expanded._toggle_expanded()
            QTest.qWait(150)

            assert manager.notify("Aviso D", "Mensaje corto", duration=0) is None
            assert manager.notify("Aviso E", "Mensaje corto", duration=0) is None
            assert _queued_titles(manager) == ["Aviso D", "Aviso E"]

            expanded._toggle_expanded()
            QTest.qWait(250)

            assert _visible_titles(manager) == [
                "Aviso A",
                "Aviso B",
                "Aviso D",
                "Aviso E",
            ]
            assert not manager.queue
        finally:
            _discard(manager)

    def test_an_aviso_that_grows_does_not_consume_the_queue(
        self, _qt_app, monkeypatch
    ):
        _use_screen(monkeypatch)
        manager = NotificationManager()
        try:
            manager.notify("Aviso A", "Mensaje corto", duration=0)
            expanded = manager.notify("Aviso B", _LONG_MESSAGE, duration=0)
            QTest.qWait(150)
            expanded._toggle_expanded()
            QTest.qWait(150)
            assert manager.notify("Aviso C", "Mensaje corto", duration=0) is None

            expanded._toggle_expanded()
            QTest.qWait(150)
            expanded._toggle_expanded()
            QTest.qWait(150)

            assert _visible_titles(manager)[-1] == "Aviso C"
            assert not manager.queue
        finally:
            _discard(manager)


class TestQueueOrderOnCapacityRefusal:
    def test_a_queued_aviso_keeps_its_turn_when_the_tray_is_full(
        self, _qt_app, monkeypatch
    ):
        """La bandeja llena no puede mandar al final al primero de la cola.

        Al llegar un aviso con la cola ocupada se programa un drenaje, y con la
        bandeja llena ese intento no cabe. El aviso tiene que volver al
        principio: si va al final, el más antiguo se pospone detrás de los
        recién llegados (R-7d2b5f91).
        """
        _use_screen(monkeypatch, 1366, 1080)
        manager = NotificationManager()
        try:
            for index in range(7):
                manager.notify(f"Aviso {index}", "Mensaje de prueba", duration=0)
            assert len(manager.notifications) == manager.MAX_NOTIFICATIONS
            assert _queued_titles(manager) == ["Aviso 5", "Aviso 6"]

            manager.notify("Aviso 7", "Mensaje de prueba", duration=0)
            QTest.qWait(150)

            assert _queued_titles(manager) == ["Aviso 5", "Aviso 6", "Aviso 7"]
            assert len(manager.notifications) == manager.MAX_NOTIFICATIONS
        finally:
            _discard(manager)
