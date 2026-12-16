# -*- coding: utf-8 -*-
"""La navegación de Configuración reutiliza sus dos animaciones de deslizamiento.

Cada apertura o cierre de un detalle creaba dos ``QPropertyAnimation`` nuevas con
el navegador como padre, así que los objetos se acumulaban durante toda la
sesión: medido en offscreen, cinco idas y vueltas dejaban veinte animaciones
vivas en un widget que no se destruye hasta cerrar la aplicación. En el equipo
del reporte (Celeron N2805, 1,9 GB de RAM) recorrer la configuración varias
veces acumulaba cientos de objetos.
"""

import pytest

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import QPropertyAnimation  # noqa: E402
from PyQt6.QtWidgets import QWidget  # noqa: E402

from lib.settings_cards import SettingsNavigator  # noqa: E402

SLIDE_WAIT_MS = 400


@pytest.fixture()
def navigator(_qt_app):
    nav = SettingsNavigator()
    nav.resize(600, 400)
    nav.show()
    nav.set_root(QWidget())
    _qt_app.processEvents()
    yield nav
    nav.close()
    nav.deleteLater()


def _wait(app):
    from PyQt6.QtTest import QTest

    QTest.qWait(SLIDE_WAIT_MS)
    app.processEvents()


def _round_trip(app, navigator):
    navigator.push(QWidget())
    _wait(app)
    navigator.pop()
    _wait(app)


class TestSlideAnimationReuse:
    def test_repeated_navigation_does_not_accumulate_animations(
        self, _qt_app, navigator
    ):
        for _ in range(5):
            _round_trip(_qt_app, navigator)
        count = len(navigator.findChildren(QPropertyAnimation))
        assert count <= 2

    def test_slide_reuses_the_same_animation_objects(self, _qt_app, navigator):
        navigator.push(QWidget())
        _wait(_qt_app)
        leaving_anim = navigator._anim
        entering_anim = navigator._anim_enter

        navigator.pop()
        _wait(_qt_app)
        navigator.push(QWidget())
        _wait(_qt_app)

        assert navigator._anim is leaving_anim
        assert navigator._anim_enter is entering_anim


class TestSlideBehaviourIsPreserved:
    def test_push_ends_with_the_detail_in_place(self, _qt_app, navigator):
        root = navigator.current()
        detail = QWidget()
        navigator.push(detail)
        _wait(_qt_app)

        assert navigator.depth() == 1
        assert not navigator.busy()
        assert detail.pos().x() == 0
        assert not root.isVisible()

    def test_pop_ends_with_the_root_in_place(self, _qt_app, navigator):
        root = navigator.current()
        navigator.push(QWidget())
        _wait(_qt_app)

        navigator.pop()
        _wait(_qt_app)

        assert navigator.depth() == 0
        assert not navigator.busy()
        assert navigator.current() is root
        assert root.isVisible()
        assert root.pos().x() == 0

    def test_set_root_during_a_slide_unblocks_navigation(self, _qt_app, navigator):
        navigator.push(QWidget())
        assert navigator.busy()

        new_root = QWidget()
        navigator.set_root(new_root)

        assert not navigator.busy()
        assert navigator.depth() == 0
        navigator.push(QWidget())
        assert navigator.busy()
