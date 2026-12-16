# -*- coding: utf-8 -*-
"""El landing reutiliza la animación que despliega el asistente lateral.

Cada despliegue o pliegue del asistente creaba un ``QPropertyAnimation`` nuevo
con el landing como padre, así que los objetos se acumulaban durante toda la
sesión: medido en offscreen, seis gestos dejaban seis animaciones vivas en un
widget que no se destruye hasta cerrar la aplicación. En el equipo del reporte
(Celeron N2805, 1,9 GB de RAM) alternar el panel mientras se espera el login
acumulaba objetos sin liberar.
"""

import pytest

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import QPropertyAnimation  # noqa: E402

from lib.github_login_landing import GitHubLoginLanding  # noqa: E402
from lib.landing_assistant import ANIMATION_MS  # noqa: E402

WAIT_MS = ANIMATION_MS + 80


@pytest.fixture()
def landing(_qt_app):
    widget = GitHubLoginLanding()
    widget.resize(900, 600)
    widget.show()
    _qt_app.processEvents()
    yield widget
    widget.close()
    widget.deleteLater()


def _wait(app):
    from PyQt6.QtTest import QTest

    QTest.qWait(WAIT_MS)
    app.processEvents()


def _toggle_round_trip(app, landing):
    landing._toggle_assistant("token")
    _wait(app)
    landing._toggle_assistant("token")
    _wait(app)


class TestRowAnimationReuse:
    def test_repeated_toggles_do_not_accumulate_animations(self, _qt_app, landing):
        for _ in range(3):
            _toggle_round_trip(_qt_app, landing)
        assert len(landing.findChildren(QPropertyAnimation)) <= 1

    def test_the_same_animation_is_reused(self, _qt_app, landing):
        landing._toggle_assistant("token")
        _wait(_qt_app)
        animation = landing._row_animation
        landing._toggle_assistant("token")
        _wait(_qt_app)
        landing._toggle_assistant("account")
        _wait(_qt_app)
        assert landing._row_animation is animation


class TestRowAnimationBehaviourIsPreserved:
    def test_collapsing_hides_the_panel_at_the_end(self, _qt_app, landing):
        landing._toggle_assistant("token")
        _wait(_qt_app)
        assert landing.assistant.isVisible()

        landing._toggle_assistant("token")
        _wait(_qt_app)
        assert not landing.assistant.isVisible()

    def test_reopening_before_the_collapse_ends_keeps_the_panel(
        self, _qt_app, landing
    ):
        landing._toggle_assistant("token")
        _wait(_qt_app)
        landing._toggle_assistant("token")
        # Sin esperar al final del pliegue se vuelve a desplegar: la animación
        # detenida no debe ocultar el panel recién abierto.
        landing._toggle_assistant("token")
        _wait(_qt_app)
        assert landing._assistant_flow == "token"
        assert landing.assistant.isVisible()
