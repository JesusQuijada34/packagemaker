# -*- coding: utf-8 -*-
"""La titlebar inmersiva reutiliza la animación de revelado y escondido.

Cada vez que el puntero tocaba el borde superior en modo inmersivo se creaba un
``QPropertyAnimation`` nuevo con la titlebar como padre. Qt conserva el objeto
C++ aunque el controlador sustituya su referencia, así que los objetos se
acumulaban durante toda la sesión: medido en offscreen, diez ciclos de
revelar/esconder dejaban veinte animaciones vivas en una barra que no se
destruye hasta cerrar la ventana.
"""

import pytest

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import QPropertyAnimation, QRect, Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QWidget  # noqa: E402

from lib import immersive_titlebar as immersive  # noqa: E402

SLIDE_MS = 40
WAIT_MS = SLIDE_MS + 80
FULL_HEIGHT = 34


class _StubScreen:
    def geometry(self):
        return QRect(0, 0, 800, 800)

    def availableGeometry(self):
        return QRect(0, 0, 800, 740)


@pytest.fixture()
def controller(_qt_app):
    window = QWidget()
    window.setWindowFlags(Qt.WindowType.FramelessWindowHint)
    window.resize(640, 480)
    titlebar = QWidget(window)
    titlebar.setFixedHeight(FULL_HEIGHT)
    window.screen = lambda: _StubScreen()
    window.toggle_frameless_maximize = lambda: None
    ctl = immersive.install_immersive_titlebar(window, titlebar)
    ctl.slide_ms = SLIDE_MS
    window.show()
    _qt_app.processEvents()
    window._pm_immersive = True
    ctl._titlebar_hidden = False
    yield ctl
    window._pm_immersive = False
    window.close()
    window.deleteLater()


def _wait(_app):
    QTest.qWait(WAIT_MS)
    _app.processEvents()


class TestSlideAnimationReuse:
    def test_repeated_reveals_do_not_accumulate_animations(self, _qt_app, controller):
        titlebar = controller.titlebar
        for _ in range(5):
            controller.conceal_titlebar()
            _wait(_qt_app)
            controller.reveal_titlebar()
            _wait(_qt_app)
        assert len(titlebar.findChildren(QPropertyAnimation)) <= 1

    def test_the_same_animation_is_reused(self, _qt_app, controller):
        controller.conceal_titlebar()
        _wait(_qt_app)
        animation = controller._animation
        assert animation is not None
        controller.reveal_titlebar()
        _wait(_qt_app)
        controller.conceal_titlebar()
        _wait(_qt_app)
        assert controller._animation is animation


class TestSlideEndState:
    def test_conceal_hides_the_titlebar(self, _qt_app, controller):
        controller.conceal_titlebar()
        _wait(_qt_app)
        assert not controller.titlebar.isVisible()
        assert controller.titlebar.maximumHeight() == 0

    def test_reveal_restores_the_full_height(self, _qt_app, controller):
        controller.conceal_titlebar()
        _wait(_qt_app)
        controller.reveal_titlebar()
        _wait(_qt_app)
        assert controller.titlebar.isVisible()
        assert controller.titlebar.maximumHeight() == 16777215

    def test_revealing_mid_conceal_keeps_the_bar_visible(self, _qt_app, controller):
        controller.conceal_titlebar()
        QTest.qWait(SLIDE_MS // 2)
        controller.reveal_titlebar()
        _wait(_qt_app)
        assert controller.titlebar.isVisible()
        assert controller.titlebar.maximumHeight() == 16777215
