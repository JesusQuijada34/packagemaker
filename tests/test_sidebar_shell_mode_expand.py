"""El sidebar de ``--shell-mode`` se vuelve a desplegar a su ancho de usuario.

R-2c6f8d31: ``enterCompactShellMode()`` fijaba ``sidebar_target_width = 60`` en
modo shell, así que el ancho «desplegado» era el mismo que el plegado. Al pulsar
el botón de plegar, el estado y el icono cambiaban a «desplegado» pero el
sidebar seguía en 60 px y los rótulos aparecían recortados. El modo ``--compact``
no tenía el problema porque conserva el ancho guardado.
"""

import pytest

pytest.importorskip("PyQt6.QtWidgets")


def _create(app, **kwargs):
    import packagemaker as pm

    win = pm.PackageTodoGUI(**kwargs)
    app.processEvents()
    return win


def _dispose(app, win):
    win.close()
    win.deleteLater()
    app.processEvents()


def test_shell_mode_keeps_the_user_width_for_expanding(_qt_app):
    win = _create(_qt_app, compact_mode=True, shell_mode=True)
    try:
        assert win.sidebar_collapsed is True
        assert win.sidebar.maximumWidth() == 60
        assert win.sidebar_target_width >= 180
    finally:
        _dispose(_qt_app, win)


def test_shell_mode_toggle_expands_to_the_user_width(_qt_app):
    win = _create(_qt_app, compact_mode=True, shell_mode=True)
    try:
        win.toggle_sidebar()
        _qt_app.processEvents()

        assert win.sidebar_collapsed is False
        assert win.sidebar.maximumWidth() == win.sidebar_target_width
        assert win.sidebar.minimumWidth() == win.sidebar_target_width
        assert win.sidebar.maximumWidth() > 60
    finally:
        _dispose(_qt_app, win)


def test_compact_mode_toggle_still_expands(_qt_app):
    win = _create(_qt_app, compact_mode=True)
    try:
        win.toggle_sidebar()
        _qt_app.processEvents()

        assert win.sidebar_collapsed is False
        assert win.sidebar.maximumWidth() == win.sidebar_target_width
        assert win.sidebar.maximumWidth() > 60
    finally:
        _dispose(_qt_app, win)
