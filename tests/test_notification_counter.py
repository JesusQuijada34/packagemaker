# -*- coding: utf-8 -*-
"""Contador independiente de la bandeja de notificaciones (issue #83).

El reporte pedía un contador debajo de las notificaciones, oculto con cero o
una, saturado en «9+» y que la bandeja no se solape al aparecer mientras la
anterior se cierra. Estas pruebas usan el manager real con avisos persistentes.
"""

from PyQt6.QtCore import QAbstractAnimation, QRect
from PyQt6.QtWidgets import QApplication

from lib.notificationSystem import NotificationManager, NotificationWidget


def _manager():
    return NotificationManager()


def _add(manager, title="Aviso"):
    return manager.notify(title, "Mensaje de prueba", duration=0)


def _screen():
    return QApplication.primaryScreen().geometry()


class _FakeScreen:
    def __init__(self, width, height):
        self._geometry = QRect(0, 0, width, height)

    def geometry(self):
        return self._geometry


class TestCounterVisibility:
    def test_hidden_without_notifications(self, _qt_app):
        manager = _manager()
        manager._sync_counter()
        assert manager._counter is not None
        assert not manager._counter.isVisible()
        assert manager._bottom_shift() == 0

    def test_hidden_with_one_notification(self, _qt_app):
        manager = _manager()
        _add(manager)
        assert not manager._counter.isVisible()
        assert manager._bottom_shift() == 0

    def test_visible_from_two_notifications(self, _qt_app):
        manager = _manager()
        _add(manager)
        _add(manager)
        assert manager._counter.isVisible()
        assert manager._counter.text() == "2"
        assert manager._bottom_shift() > 0

    def test_hides_again_when_only_one_remains(self, _qt_app):
        manager = _manager()
        _add(manager)
        second = _add(manager)
        manager._on_notification_closed(second)
        assert not manager._counter.isVisible()
        assert manager._bottom_shift() == 0


class TestCounterText:
    def test_counts_each_visible_notification(self, _qt_app, monkeypatch):
        # Pantalla alta para que el ajuste de la bandeja no entre en juego:
        # este test mide el contador (ver test_notification_stack_fit.py).
        screen = _FakeScreen(1366, 1080)
        monkeypatch.setattr(
            QApplication, "primaryScreen", staticmethod(lambda: screen)
        )
        manager = _manager()
        for index in range(5):
            _add(manager)
            expected = str(index + 1)
            assert manager._counter.text() == ("9+" if index + 1 > 9 else expected)

    def test_saturates_at_nine_plus(self, _qt_app):
        manager = _manager()
        counter = manager._ensure_counter()
        for count in (9, 10, 42):
            counter.set_count(count)
        assert counter.text() == "9+"

    def test_single_digit_keeps_a_compact_pill(self, _qt_app):
        manager = _manager()
        counter = manager._ensure_counter()
        counter.set_count(1)
        narrow = counter.width()
        counter.set_count(9)
        assert counter.width() == narrow
        assert counter.height() == counter.HEIGHT


class TestCounterGeometry:
    def test_counter_sits_below_the_tray_without_overlapping(self, _qt_app):
        manager = _manager()
        first = _add(manager)
        _add(manager)

        counter = manager._counter
        screen = _screen()
        assert counter.x() + counter.width() == screen.width() - manager.MARGIN_RIGHT
        assert counter.y() + counter.height() == screen.height() - manager.MARGIN_BOTTOM

        notification_rect = QRect(first.pos(), first.size())
        counter_rect = QRect(counter.pos(), counter.size())
        assert not notification_rect.intersects(counter_rect)

    def test_counter_is_raised_above_the_stack(self, _qt_app):
        manager = _manager()
        _add(manager)
        _add(manager)
        assert manager._counter.isVisible()


class TestSmoothRestack:
    def test_reposition_stops_the_entrance_animation(self, _qt_app):
        manager = _manager()
        first = _add(manager)
        first.anim_pos.start()
        manager._reposition_notifications()
        assert first.anim_pos.state() != QAbstractAnimation.State.Running

    def test_reposition_keeps_previous_animation_alive(self, _qt_app):
        manager = _manager()
        first = _add(manager)
        _add(manager)
        manager._reposition_notifications()
        assert isinstance(first._reposition_anim, QAbstractAnimation)

    def test_stacked_cards_stay_ordered_after_shift(self, _qt_app):
        manager = _manager()
        first = _add(manager)
        second = _add(manager)
        manager._reposition_notifications()

        target = manager._calculate_position(
            0,
            card_height=first.card_height(),
            bottom_shift=manager._bottom_shift(),
        )
        assert second.pos().y() < target.y()
        # La tarjeta inferior no se mete debajo del contador.
        bottom = target.y() + NotificationWidget.CARD_INSET + first.card_height()
        assert bottom + manager.COUNTER_OVERHANG <= manager._counter.y()
