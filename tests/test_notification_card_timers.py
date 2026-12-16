# -*- coding: utf-8 -*-
"""Cierre automático de la tarjeta de notificación (issue #136).

La tarjeta programa su propio cierre con un único temporizador: antes usaba
``QTimer.singleShot`` (imposible de pausar) y dejaba además un sondeo de 100 ms
que no hacía nada mientras el aviso estaba en pantalla.
"""

import pytest

from lib.notification_types import NotificationData

LONG_MESSAGE = "Texto muy largo. " * 60


@pytest.fixture
def app():
    QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
    application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield application
    application.processEvents()


def _widget(message="Mensaje", **kwargs):
    from lib.notification_card import NotificationWidget

    return NotificationWidget(NotificationData(title="Aviso", message=message, **kwargs))


def _show(widget, app):
    from PyQt6.QtCore import QPoint

    widget.show_notification(QPoint(100, 100))
    app.processEvents()
    return widget


class TestAutoCloseTimer:
    def test_show_arms_the_close_timer(self, app):
        widget = _show(_widget(duration=5000), app)
        try:
            assert widget._close_timer.isActive()
            # ``remainingTime()`` puede superar el intervalo con el temporizador
            # grueso de Qt (hasta un 5 %): el contrato es la duración armada.
            assert widget._close_timer.interval() == 5000
            assert widget._close_timer.remainingTime() > 0
        finally:
            widget.close_notification(force=True)
            widget.deleteLater()

    def test_persistent_notification_arms_no_timer(self, app):
        widget = _show(_widget(duration=0), app)
        try:
            assert not widget._close_timer.isActive()
        finally:
            widget.close_notification(force=True)
            widget.deleteLater()

    def test_timer_fires_and_starts_closing(self, app):
        QtTest = pytest.importorskip("PyQt6.QtTest")

        widget = _show(_widget(duration=40), app)
        try:
            QtTest.QTest.qWait(200)
            assert widget._closing
        finally:
            widget.deleteLater()

    def test_closing_stops_the_timer(self, app):
        widget = _show(_widget(duration=5000), app)
        try:
            widget.close_notification(force=True)
            assert not widget._close_timer.isActive()
            widget._arm_auto_close()
            assert not widget._close_timer.isActive()
        finally:
            widget.deleteLater()

    def test_card_owns_no_periodic_poll_timer(self, app):
        """El antiguo sondeo de 100 ms no debe volver."""
        from PyQt6.QtCore import QTimer

        widget = _show(_widget(duration=5000), app)
        try:
            timers = widget.findChildren(QTimer)
            assert timers == [widget._close_timer]
            assert widget._close_timer.isSingleShot()
        finally:
            widget.close_notification(force=True)
            widget.deleteLater()


class TestHoverPausesAutoClose:
    """El puntero encima detiene el cierre; al salir vuelve la duración.

    ``_arm_auto_close`` documenta que un aviso bajo el puntero no se cierra,
    pero sólo se comprobaba al programar: un temporizador ya armado seguía
    contando, disparaba a mitad del hover y se reprogramaba cada 500 ms. Al
    salir quedaba ese grace de 500 ms en vez de la duración configurada.
    """

    @staticmethod
    def _enter(widget):
        from PyQt6.QtCore import QPointF
        from PyQt6.QtGui import QEnterEvent

        widget.enterEvent(
            QEnterEvent(QPointF(10, 10), QPointF(10, 10), QPointF(10, 10))
        )

    def test_hover_stops_the_close_timer(self, app):
        widget = _show(_widget(duration=5000), app)
        try:
            assert widget._close_timer.isActive()

            self._enter(widget)

            assert widget.is_hovered
            assert not widget._close_timer.isActive()
        finally:
            widget.close_notification(force=True)
            widget.deleteLater()

    def test_hover_keeps_the_configured_duration(self, app):
        QtTest = pytest.importorskip("PyQt6.QtTest")
        from PyQt6.QtCore import QEvent

        widget = _show(_widget(duration=60), app)
        try:
            self._enter(widget)
            # El plazo original vence mientras el puntero sigue encima.
            QtTest.QTest.qWait(200)
            assert not widget._closing

            widget.leaveEvent(QEvent(QEvent.Type.Leave))

            assert widget._close_timer.isActive()
            assert widget._close_timer.interval() == 60
        finally:
            widget.close_notification(force=True)
            widget.deleteLater()


class TestExpandedCardKeepsTheDeadline:
    def test_expanding_pauses_and_collapsing_resumes(self, app):
        widget = _show(_widget(LONG_MESSAGE, duration=5000), app)
        try:
            assert not widget.expand_btn.isHidden()
            assert widget._close_timer.isActive()

            widget._toggle_expanded()
            assert widget._expanded
            assert not widget._close_timer.isActive()

            widget._toggle_expanded()
            assert not widget._expanded
            assert widget._close_timer.isActive()
        finally:
            widget.close_notification(force=True)
            widget.deleteLater()

    def test_leaving_after_collapsing_rearms_the_timer(self, app):
        """Contraer con el puntero encima no programa cierre; al salir, sí."""
        from PyQt6.QtCore import QEvent

        widget = _show(_widget(LONG_MESSAGE, duration=5000), app)
        try:
            widget.is_hovered = True
            widget._toggle_expanded()
            widget._toggle_expanded()
            assert not widget._close_timer.isActive()

            widget.leaveEvent(QEvent(QEvent.Type.Leave))
            assert widget._close_timer.isActive()
        finally:
            widget.close_notification(force=True)
            widget.deleteLater()

    def test_leaving_a_still_expanded_card_keeps_it_open(self, app):
        from PyQt6.QtCore import QEvent

        widget = _show(_widget(LONG_MESSAGE, duration=5000), app)
        try:
            widget.is_hovered = True
            widget._toggle_expanded()
            widget.leaveEvent(QEvent(QEvent.Type.Leave))
            assert widget._expanded
            assert not widget._close_timer.isActive()
        finally:
            widget.close_notification(force=True)
            widget.deleteLater()
