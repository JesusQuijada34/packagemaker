# -*- coding: utf-8 -*-
"""La bandeja de notificaciones respeta el área útil de la pantalla.

En Windows la barra de tareas ocupa el borde inferior y ``geometry()`` la
incluye: el contador de avisos quedaba detrás de la barra y el pie de la
tarjeta tapado (issue #136). La bandeja se coloca con ``availableGeometry()``,
como el resto de ventanas de la aplicación, y respeta el origen del área útil
cuando la barra está arriba.
"""

from PyQt6.QtCore import QRect

from lib.notificationSystem import NotificationManager, NotificationWidget


class _FakeScreen:
    def __init__(self, geometry, available=None):
        self._geometry = geometry
        self._available = available

    def geometry(self):
        return self._geometry

    def availableGeometry(self):
        if self._available is not None:
            return self._available
        return self._geometry


class _LegacyScreen:
    """Pantalla sin ``availableGeometry`` (doble de pruebas antiguo)."""

    def __init__(self, width, height):
        self._geometry = QRect(0, 0, width, height)

    def geometry(self):
        return self._geometry


def _use_screen(monkeypatch, geometry, available=None):
    from PyQt6.QtWidgets import QApplication

    screen = _FakeScreen(geometry, available)
    monkeypatch.setattr(
        QApplication, "primaryScreen", staticmethod(lambda: screen)
    )
    return screen


def _add(manager, index=0):
    return manager.notify(f"Aviso {index}", "Mensaje de prueba", duration=0)


def _card_bottom(notification):
    return (
        notification.pos().y()
        + NotificationWidget.CARD_INSET
        + notification.card_height()
    )


class TestWorkArea:
    def test_card_stops_above_the_taskbar(self, _qt_app, monkeypatch):
        _use_screen(
            monkeypatch,
            QRect(0, 0, 1366, 768),
            QRect(0, 0, 1366, 728),
        )
        manager = NotificationManager()
        try:
            notification = _add(manager)
            assert notification is not None
            assert _card_bottom(notification) == 728 - manager.MARGIN_BOTTOM
        finally:
            for item in manager.notifications:
                item.deleteLater()

    def test_counter_sits_above_the_taskbar(self, _qt_app, monkeypatch):
        _use_screen(
            monkeypatch,
            QRect(0, 0, 1366, 768),
            QRect(0, 0, 1366, 728),
        )
        manager = NotificationManager()
        try:
            _add(manager, 0)
            _add(manager, 1)
            counter = manager._counter
            assert counter.isVisible()
            assert (
                counter.pos().y() + counter.height()
                == 728 - manager.MARGIN_BOTTOM
            )
        finally:
            for item in manager.notifications:
                item.deleteLater()

    def test_stack_stays_inside_the_work_area(self, _qt_app, monkeypatch):
        _use_screen(
            monkeypatch,
            QRect(0, 0, 1366, 768),
            QRect(0, 0, 1366, 728),
        )
        manager = NotificationManager()
        try:
            for index in range(7):
                _add(manager, index)
            assert manager.notifications
            assert manager.queue
            for notification in manager.notifications:
                assert notification.pos().y() >= manager.TOP_MARGIN
                assert _card_bottom(notification) <= 728
        finally:
            for item in manager.notifications:
                item.deleteLater()

    def test_work_area_origin_offsets_the_stack(self, _qt_app, monkeypatch):
        # Barra de tareas arriba: el área útil empieza en y = 40.
        _use_screen(
            monkeypatch,
            QRect(0, 0, 1366, 768),
            QRect(0, 40, 1366, 728),
        )
        manager = NotificationManager()
        try:
            notification = _add(manager)
            assert _card_bottom(notification) == 40 + 728 - manager.MARGIN_BOTTOM
            for index in range(1, 7):
                _add(manager, index)
            for item in manager.notifications:
                assert item.pos().y() >= 40 + manager.TOP_MARGIN
                assert _card_bottom(item) <= 40 + 728
        finally:
            for item in manager.notifications:
                item.deleteLater()

    def test_falls_back_to_geometry_without_available_area(
        self, _qt_app, monkeypatch
    ):
        from PyQt6.QtWidgets import QApplication

        monkeypatch.setattr(
            QApplication,
            "primaryScreen",
            staticmethod(lambda: _LegacyScreen(1366, 768)),
        )
        manager = NotificationManager()
        try:
            notification = _add(manager)
            assert _card_bottom(notification) == 768 - manager.MARGIN_BOTTOM
        finally:
            for item in manager.notifications:
                item.deleteLater()
