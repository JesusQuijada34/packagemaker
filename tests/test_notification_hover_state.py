# -*- coding: utf-8 -*-
"""El recorte del hover sobrevive a los cambios de contenido (issue #136).

La tarjeta se contrae 2 px por lado con el puntero encima. Cualquier cambio de
contenido (ampliar el mensaje, actualizar el texto de un aviso de progreso)
llama a ``_resize_to_content()``, que devolvía el contenedor a su geometría
completa: la tarjeta daba un salto de 2 px bajo el puntero y ya no volvía a
contraerse hasta salir y entrar de nuevo. Además cada hover creaba dos
``QPropertyAnimation`` nuevas sin padre; ahora hay una sola por tarjeta.
"""

import pytest

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import QEvent, QPoint, QPointF, QPropertyAnimation  # noqa: E402
from PyQt6.QtGui import QEnterEvent  # noqa: E402

from lib.notification_card import NotificationWidget  # noqa: E402
from lib.notification_types import NotificationData  # noqa: E402

LONG_MESSAGE = "Texto muy largo para forzar el botón de ampliar. " * 12


@pytest.fixture
def app(_qt_app):
    return _qt_app


def _card(message=LONG_MESSAGE, **kwargs):
    card = NotificationWidget(NotificationData(title="Aviso", message=message, **kwargs))
    card.show_notification(QPoint(100, 100))
    _wait(200)
    return card


def _wait(ms):
    from PyQt6.QtTest import QTest

    QTest.qWait(ms)


def _enter(card):
    card.enterEvent(QEnterEvent(QPointF(10, 10), QPointF(10, 10), QPointF(10, 10)))
    _wait(200)


def _leave(card):
    card.leaveEvent(QEvent(QEvent.Type.Leave))
    _wait(200)


class TestHoverSurvivesContentChanges:
    def test_expanding_while_hovered_keeps_the_inset(self, app):
        card = _card()
        try:
            _enter(card)
            assert card.container.geometry() == card._hovered_geometry()

            card._toggle_expanded()
            _wait(200)

            assert card._expanded
            assert card.container.geometry() == card._hovered_geometry()
            assert card.container.geometry() != card._card_geometry()
        finally:
            card.close_notification(force=True)
            card.deleteLater()

    def test_updating_the_message_while_hovered_keeps_the_inset(self, app):
        card = _card()
        try:
            _enter(card)
            card.set_message("Otro mensaje aún más largo. " * 20)
            _wait(200)

            assert card.container.geometry() == card._hovered_geometry()
        finally:
            card.close_notification(force=True)
            card.deleteLater()

    def test_leaving_after_expanding_restores_the_full_card(self, app):
        card = _card()
        try:
            _enter(card)
            card._toggle_expanded()
            _wait(200)

            _leave(card)

            assert card.container.geometry() == card._card_geometry()
        finally:
            card.close_notification(force=True)
            card.deleteLater()


class TestHoverAnimationIsReused:
    def test_one_animation_for_every_hover(self, app):
        card = _card()
        try:
            _enter(card)
            animation = card._hover_animation
            assert isinstance(animation, QPropertyAnimation)
            assert animation.parent() is card
            assert bytes(animation.propertyName()) == b"geometry"

            for _ in range(3):
                _leave(card)
                _enter(card)
                assert card._hover_animation is animation
        finally:
            card.close_notification(force=True)
            card.deleteLater()

    def test_hover_cycles_do_not_add_animation_children(self, app):
        card = _card()
        try:
            _enter(card)
            _leave(card)
            before = len(card.findChildren(QPropertyAnimation))

            for _ in range(5):
                _enter(card)
                _leave(card)

            assert len(card.findChildren(QPropertyAnimation)) == before
        finally:
            card.close_notification(force=True)
            card.deleteLater()
