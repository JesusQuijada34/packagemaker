# -*- coding: utf-8 -*-
"""La bandeja de notificaciones respeta el orden de llegada (issue #136).

Cuando la bandeja está llena los avisos esperan en ``queue``. Dos caminos la
desordenaban: un aviso nuevo se mostraba antes que los encolados, y un aviso
encolado que no cabía al liberarse un hueco volvía al final de la cola, así que
el más antiguo podía posponerse indefinidamente detrás de los recién llegados.
Estas pruebas usan el manager real con una pantalla simulada de 1366x768, donde
sólo caben cuatro tarjetas cortas.
"""

from PyQt6.QtCore import QRect
from PyQt6.QtTest import QTest

from lib.notificationSystem import NotificationManager

_LONG_MESSAGE = "linea de mensaje larga " * 30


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


def _queued_titles(manager):
    return [entry.title for entry in manager.queue]


def _visible_titles(manager):
    return [item.data.title for item in manager.notifications]


def _fill(manager, count=7):
    for index in range(count):
        manager.notify(f"Aviso {index}", "Mensaje de prueba", duration=0)


def _discard(manager):
    for notification in manager.notifications:
        notification.deleteLater()
    manager.notifications.clear()
    manager.queue.clear()


class TestQueueKeepsArrivalOrder:
    def test_a_new_notification_waits_behind_the_queue(self, _qt_app, monkeypatch):
        """El que llega con un hueco libre no adelanta a los encolados."""
        _use_screen(monkeypatch)
        manager = NotificationManager()
        try:
            _fill(manager)
            assert manager.queue
            oldest = manager.queue[0].title

            manager._on_notification_closed(manager.notifications[0])
            newcomer = manager.notify("Nuevo", "Llega justo después", duration=0)

            assert newcomer is None
            assert _queued_titles(manager)[0] == oldest
            assert _queued_titles(manager)[-1] == "Nuevo"

            QTest.qWait(300)
            assert oldest in _visible_titles(manager)
            assert "Nuevo" not in _visible_titles(manager)
        finally:
            _discard(manager)

    def test_a_notification_that_does_not_fit_keeps_its_turn(
        self, _qt_app, monkeypatch
    ):
        """Un encolado que no cabe al intentar mostrarlo no va al final."""
        _use_screen(monkeypatch)
        manager = NotificationManager()
        try:
            for index in range(4):
                manager.notify(f"Aviso {index}", "Mensaje de prueba", duration=0)
            assert len(manager.notifications) == 4

            long_notice = manager.notify("Largo", _LONG_MESSAGE, duration=0)
            assert long_notice is None
            manager.notify("Nuevo", "corto", duration=0)
            assert _queued_titles(manager) == ["Largo", "Nuevo"]

            # La bandeja sigue llena: el encolado no cabe y debe conservar su
            # turno en vez de pasar al final de la cola.
            manager._drain_queue()
            assert _queued_titles(manager) == ["Largo", "Nuevo"]
            assert "Nuevo" not in _visible_titles(manager)
        finally:
            _discard(manager)

    def test_the_queue_drains_in_order_once_the_stack_has_room(
        self, _qt_app, monkeypatch
    ):
        """Al liberarse hueco, el más antiguo aparece antes que el recién llegado."""
        _use_screen(monkeypatch)
        manager = NotificationManager()
        try:
            for index in range(4):
                manager.notify(f"Aviso {index}", "Mensaje de prueba", duration=0)
            manager.notify("Largo", _LONG_MESSAGE, duration=0)
            manager.notify("Nuevo", "corto", duration=0)
            assert _queued_titles(manager) == ["Largo", "Nuevo"]

            manager._on_notification_closed(manager.notifications[0])
            QTest.qWait(300)
            assert "Largo" in _visible_titles(manager)
            assert "Nuevo" not in _visible_titles(manager)
            assert _queued_titles(manager) == ["Nuevo"]

            manager._on_notification_closed(manager.notifications[0])
            QTest.qWait(300)
            assert _visible_titles(manager)[-1] == "Nuevo"
            assert _queued_titles(manager) == []
        finally:
            _discard(manager)
