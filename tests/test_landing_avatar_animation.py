# -*- coding: utf-8 -*-
"""El landing reutiliza la animación del avatar al iniciar sesión.

Cada inicio de sesión creaba un ``QGraphicsOpacityEffect`` y un
``QPropertyAnimation`` nuevos con el landing como padre. El landing no se
destruye hasta cerrar la aplicación, así que los objetos se acumulaban: medido
en offscreen, cinco inicios de sesión dejaban cinco animaciones vivas en el
equipo del reporte (Celeron N2805, 1,9 GB de RAM).
"""

import pytest

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import QPropertyAnimation  # noqa: E402
from PyQt6.QtGui import QColor, QPixmap  # noqa: E402

from lib.github_login_landing import GitHubLoginLanding  # noqa: E402

WAIT_MS = 400


@pytest.fixture()
def landing(_qt_app):
    widget = GitHubLoginLanding()
    widget.resize(900, 600)
    widget.show()
    _qt_app.processEvents()
    yield widget
    widget.close()
    widget.deleteLater()


def _avatar_pixmap() -> QPixmap:
    pixmap = QPixmap(64, 64)
    pixmap.fill(QColor("#0078d4"))
    return pixmap


def _swap(app, landing, times=1):
    from PyQt6.QtTest import QTest

    pixmap = _avatar_pixmap()
    for _ in range(times):
        landing._animate_avatar_swap(pixmap)
        QTest.qWait(WAIT_MS)
        app.processEvents()


class TestAvatarAnimationReuse:
    def test_repeated_swaps_do_not_accumulate_animations(self, _qt_app, landing):
        _swap(_qt_app, landing, times=5)
        assert len(landing.findChildren(QPropertyAnimation)) <= 1

    def test_the_same_animation_and_effect_are_reused(self, _qt_app, landing):
        _swap(_qt_app, landing)
        animation = landing._avatar_animation
        effect = landing._avatar_effect
        _swap(_qt_app, landing)
        assert landing._avatar_animation is animation
        assert landing._avatar_effect is effect
        assert landing.avatar.graphicsEffect() is effect

    def test_swap_fades_the_new_avatar_in(self, _qt_app, landing):
        from PyQt6.QtTest import QTest

        landing._animate_avatar_swap(_avatar_pixmap())
        assert landing._avatar_effect.opacity() < 1.0
        QTest.qWait(WAIT_MS)
        _qt_app.processEvents()
        assert landing._avatar_effect.opacity() == pytest.approx(1.0)

    def test_missing_avatar_keeps_the_default_pixmap(self, _qt_app, landing):
        _swap(_qt_app, landing)
        landing._set_avatar(None)
        assert landing.avatar.pixmap() is not None
        assert not landing.avatar.pixmap().isNull()
        assert landing._avatar_animation is not None
