# -*- coding: utf-8 -*-
"""El reacomodo de la bandeja reutiliza una animación por tarjeta (issue #136).

Cada aviso que se cierra, se expande o hace aparecer el contador reacomoda los
demás. La versión anterior creaba un ``QPropertyAnimation`` nuevo en cada
reacomodo con la tarjeta como padre, así que los objetos se acumulaban durante
toda la sesión. En el equipo del reporte (Celeron N2805, 1,9 GB de RAM) una
bandeja de cinco avisos dejaba un objeto vivo por tarjeta y reacomodo.
"""

import pytest

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import QPropertyAnimation, QRect  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from lib.notificationSystem import NotificationManager  # noqa: E402


class _FakeScreen:
    """Pantalla alta y disponible: el ajuste de la bandeja no debe encolar."""

    def __init__(self, width=1366, height=1080):
        self._geometry = QRect(0, 0, width, height)

    def geometry(self):
        return self._geometry

    def availableGeometry(self):
        return self._geometry


@pytest.fixture()
def manager(_qt_app, monkeypatch):
    screen = _FakeScreen()
    monkeypatch.setattr(
        QApplication, "primaryScreen", staticmethod(lambda: screen)
    )
    return NotificationManager()


def _cards(manager, count=3):
    cards = [
        manager.notify(f"Aviso {index}", "Mensaje de prueba", duration=0)
        for index in range(count)
    ]
    assert all(card is not None for card in cards)
    return cards


def _animation_count(card):
    return len(card.findChildren(QPropertyAnimation))


class TestRepositionAnimationReuse:
    def test_repeated_repositions_do_not_accumulate_animations(self, _qt_app, manager):
        cards = _cards(manager)
        _qt_app.processEvents()
        # El primer reacomodo crea la animación reutilizable de cada tarjeta;
        # a partir de ahí el número de objetos debe quedarse quieto.
        manager._reposition_notifications()
        _qt_app.processEvents()
        baseline = [_animation_count(card) for card in cards]
        for _ in range(12):
            manager._reposition_notifications()
            _qt_app.processEvents()
        assert [_animation_count(card) for card in cards] == baseline

    def test_reposition_keeps_one_animation_per_card(self, _qt_app, manager):
        cards = _cards(manager)
        _qt_app.processEvents()
        manager._reposition_notifications()
        first_animations = [card._reposition_anim for card in cards]
        manager._reposition_notifications()
        assert [card._reposition_anim for card in cards] == first_animations

    def test_the_reused_animation_ends_at_the_stacked_position(self, _qt_app, manager):
        cards = _cards(manager, count=2)
        _qt_app.processEvents()
        manager._reposition_notifications()
        top = cards[-1]
        expected = manager._calculate_position(
            len(manager.notifications) - 1,
            card_height=top.card_height(),
            preceding=manager.notifications[:-1],
            bottom_shift=manager._bottom_shift(),
        )
        animation = top._reposition_anim
        assert animation.endValue() == expected
        manager._reposition_notifications()
        assert top._reposition_anim is animation
        assert animation.endValue() == expected
