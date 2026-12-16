# -*- coding: utf-8 -*-
"""El landing reutiliza sus animaciones de entrada, salida y de la tarjeta.

Revelar el landing, ensanchar la tarjeta al iniciar sesión y fundirlo al
terminar creaba un ``QPropertyAnimation`` nuevo con el landing como padre en
cada intento. Qt conserva el objeto C++ aunque la referencia de Python cambie,
así que cada inicio y cierre de sesión dejaba tres animaciones vivas hasta
cerrar la aplicación.
"""

import pytest

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import QPropertyAnimation  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402

from lib.github_login_landing import CARD_EXPAND, CARD_WIDTH, GitHubLoginLanding  # noqa: E402

WAIT_MS = 520


@pytest.fixture()
def landing(_qt_app):
    widget = GitHubLoginLanding()
    widget.resize(900, 600)
    yield widget
    widget.close()
    widget.deleteLater()


def _wait(app):
    QTest.qWait(WAIT_MS)
    app.processEvents()


class TestRevealAnimationReuse:
    def test_repeated_reveals_do_not_accumulate_animations(self, _qt_app, landing):
        for _ in range(5):
            landing.reveal()
            _wait(_qt_app)
        assert len(landing.findChildren(QPropertyAnimation)) <= 1

    def test_the_same_animation_is_reused(self, _qt_app, landing):
        landing.reveal()
        _wait(_qt_app)
        animation = landing._reveal_animation
        assert animation is not None
        landing.reveal()
        _wait(_qt_app)
        assert landing._reveal_animation is animation

    def test_reveal_ends_fully_opaque(self, _qt_app, landing):
        landing.reveal()
        _wait(_qt_app)
        assert landing.windowOpacity() == pytest.approx(1.0)


class TestCardAnimationReuse:
    def test_repeated_logins_do_not_accumulate_animations(self, _qt_app, landing):
        for _ in range(3):
            landing._expand_card()
            _wait(_qt_app)
        assert len(landing.findChildren(QPropertyAnimation)) <= 1

    def test_the_card_ends_at_the_expanded_width(self, _qt_app, landing):
        landing.show()
        _wait(_qt_app)
        landing._expand_card()
        _wait(_qt_app)
        assert landing.card.minimumWidth() == CARD_WIDTH + CARD_EXPAND
        assert landing.card.maximumWidth() == CARD_WIDTH + CARD_EXPAND

    def test_resetting_the_landing_stops_a_running_expansion(self, _qt_app, landing):
        landing.show()
        _wait(_qt_app)
        landing._expand_card()
        landing.reset_to_initial_state()
        _wait(_qt_app)
        assert landing.card.width() == CARD_WIDTH


class TestExitAnimationReuse:
    def test_repeated_finishes_do_not_accumulate_animations(self, _qt_app, landing):
        for index in range(3):
            landing._finish(f"perfil-{index}")
            _wait(_qt_app)
        assert len(landing.findChildren(QPropertyAnimation)) <= 1

    def test_every_finish_emits_its_own_profile(self, _qt_app, landing):
        received = []
        landing.finished.connect(received.append)
        landing.show()
        landing._finish("perfil-uno")
        _wait(_qt_app)
        landing._finish("perfil-dos")
        _wait(_qt_app)
        assert received == ["perfil-uno", "perfil-dos"]

    def test_a_full_login_cycle_keeps_three_animations_at_most(self, _qt_app, landing):
        landing.show()
        for index in range(3):
            landing.reveal()
            _wait(_qt_app)
            landing._expand_card()
            _wait(_qt_app)
            landing._finish(f"perfil-{index}")
            _wait(_qt_app)
        assert len(landing.findChildren(QPropertyAnimation)) <= 3
