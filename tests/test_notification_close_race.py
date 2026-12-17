# -*- coding: utf-8 -*-
"""Cerrar dos avisos a la vez no deja tarjetas fantasma en la bandeja.

``NotificationManager._reposition_notifications()`` anima la propiedad ``pos``
de cada tarjeta visible para reacomodar la pila. Qt admite una sola animación
por propiedad y objeto: al arrancar el reacomodo sobre una tarjeta que ya estaba
saliendo, detenía su animación de salida **sin** emitir ``finished``. La tarjeta
quedaba en la lista con ``_closing`` a True, invisible y sin poder cerrarse, y
gastaba un hueco de la bandeja hasta cerrar la aplicación (issue #136).

El caso se da en el uso normal: dos avisos con la misma duración vencen a la
vez, o el usuario pulsa la «x» de dos seguidos.
"""

import pytest

LONG_MESSAGE = "Texto de prueba para el aviso. " * 4


@pytest.fixture
def app():
    QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
    application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield application
    application.processEvents()


def _notify(manager, title, duration=0):
    return manager.notify(title, LONG_MESSAGE, duration=duration)


def _wait_for_entrance():
    from PyQt6.QtTest import QTest

    QTest.qWait(400)


def _wait_for_exit():
    from PyQt6.QtTest import QTest

    QTest.qWait(800)


class TestSimultaneousClose:
    def test_two_manual_closes_leave_no_card_behind(self, app):
        from lib.notificationSystem import NotificationManager

        manager = NotificationManager()
        first = _notify(manager, "Primero")
        second = _notify(manager, "Segundo")
        _wait_for_entrance()

        first.close_notification(force=True)
        second.close_notification(force=True)
        _wait_for_exit()

        assert manager.notifications == []

    def test_two_auto_closes_leave_no_card_behind(self, app):
        from lib.notificationSystem import NotificationManager

        manager = NotificationManager()
        _notify(manager, "Primero", duration=60)
        _notify(manager, "Segundo", duration=60)
        _wait_for_entrance()

        _wait_for_exit()

        assert manager.notifications == []

    def test_reposition_keeps_the_exit_animation_running(self, app):
        from PyQt6.QtCore import QAbstractAnimation

        from lib.notificationSystem import NotificationManager

        manager = NotificationManager()
        first = _notify(manager, "Primero")
        _notify(manager, "Segundo")
        _wait_for_entrance()

        first.close_notification(force=True)
        manager._reposition_notifications()

        assert first.anim_out.state() == QAbstractAnimation.State.Running

    def test_the_tray_keeps_its_capacity_after_two_closes(self, app):
        from lib.notificationSystem import NotificationManager

        manager = NotificationManager()
        _notify(manager, "Uno")
        _notify(manager, "Dos")
        _notify(manager, "Tres")
        _wait_for_entrance()
        closing = list(manager.notifications)[:2]
        for notification in closing:
            notification.close_notification(force=True)
        _wait_for_exit()

        assert len(manager.notifications) == 1
        assert _notify(manager, "Cuatro") is not None
        assert _notify(manager, "Cinco") is not None
        assert len(manager.notifications) == 3
        assert not manager.queue
