"""La barra lateral se pliega y despliega con una transición real.

R-3a7c5e92: ``_apply_sidebar_state()`` fijaba ``maximumWidth`` al ancho final
antes de crear la animación, así que el valor de inicio y el de destino eran el
mismo y el sidebar saltaba de golpe. El mínimo tampoco puede adelantarse al
ancho final: forzaría el mismo salto durante la expansión.
"""

import pytest

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtTest import QTest

ANIMATION_MS = 220
SETTLE_MS = ANIMATION_MS + 180


@pytest.fixture
def window(_qt_app):
    import packagemaker as pm

    win = pm.PackageTodoGUI()
    win.show()
    _qt_app.processEvents()
    yield win
    # Dejar que cualquier transición en curso termine antes de destruir la
    # ventana: una animación viva sobre un widget borrado aborta el proceso.
    QTest.qWait(SETTLE_MS)
    win.close()
    win.deleteLater()
    _qt_app.processEvents()


def test_collapse_animates_instead_of_snapping(window, _qt_app):
    start = window.sidebar.maximumWidth()

    window.toggle_sidebar()

    assert window.sidebar_collapsed is True
    assert window.sidebar.maximumWidth() == start, "el ancho saltó al valor final"

    QTest.qWait(SETTLE_MS)

    assert window.sidebar.maximumWidth() == 60
    assert window.sidebar.minimumWidth() == 60


def test_expand_animates_back_to_the_user_width(window, _qt_app):
    target = window.sidebar_target_width
    window.toggle_sidebar()
    QTest.qWait(SETTLE_MS)
    assert window.sidebar.maximumWidth() == 60

    window.toggle_sidebar()

    assert window.sidebar_collapsed is False
    assert window.sidebar.maximumWidth() == 60, "la expansión saltó al ancho final"
    assert window.sidebar.minimumWidth() == 60

    QTest.qWait(SETTLE_MS)

    assert window.sidebar.maximumWidth() == target
    assert window.sidebar.minimumWidth() == target


def test_compact_mode_applies_the_final_width_without_animation(_qt_app):
    import packagemaker as pm

    win = pm.PackageTodoGUI(compact_mode=True)
    try:
        assert win.sidebar_collapsed is True
        assert win.sidebar.maximumWidth() == 60
        assert win.sidebar.minimumWidth() == 60
        assert win.sidebar_animation is None
    finally:
        win.close()
        win.deleteLater()
        _qt_app.processEvents()
