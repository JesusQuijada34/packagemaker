# -*- coding: utf-8 -*-
"""Una ventana cerrada no sigue sondeando ni repintando otras ventanas.

``theme_timer`` se creaba sin padre y ``closeEvent`` no lo detenía: tras el
cierre animado el temporizador seguía vivo y, al detectar un cambio de tema,
``apply_theme()`` repintaba **todas** las barras de acción del proceso. Eso
hacía intermitente ``test_reapplying_the_same_bar_theme_does_not_repolish`` en
la suite completa, porque una ventana anterior con otro ``last_theme_mode``
re-pulía la barra de la ventana en curso.
"""

import time

import pytest

QtWidgets = pytest.importorskip("PyQt6.QtWidgets")


def _new_window():
    import lib.i18n as i18n
    import packagemaker

    i18n.i18n.initialize(QtWidgets.QApplication.instance(), "es")
    return packagemaker.PackageTodoGUI()


def _pump(app, seconds: float) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.005)


def test_window_owns_its_theme_timer(_qt_app):
    window = _new_window()
    try:
        assert window.theme_timer.parent() is window
    finally:
        window._force_close = True
        window.close()
        _qt_app.processEvents()


def test_closing_stops_the_periodic_probes(_qt_app):
    window = _new_window()
    assert window.theme_timer.isActive()
    patch_timer = getattr(window, "_patch_timer", None)
    window.close()
    _qt_app.processEvents()
    assert not window.theme_timer.isActive()
    if patch_timer is not None:
        assert not patch_timer.isActive()


def test_a_closed_window_cannot_repaint_another_windows_bar(_qt_app):
    from PyQt6.QtCore import QEvent, QObject

    from lib import page_action_bar as pab
    import packagemaker

    first = _new_window()
    # Deja un tema pendiente distinto del del sistema: si el temporizador
    # siguiera vivo, la siguiente pasada repintaría todas las barras.
    system = packagemaker.system_theme_mode()
    first.last_theme_mode = "light" if system == "dark" else "dark"
    first.theme_timer.setInterval(10)
    first.close()
    _qt_app.processEvents()

    second = _new_window()
    try:
        second.page_create
        bar = second.page_create._pm_action_bar
        pab.apply_action_bar_theme(True, "#0078D4")
        _qt_app.processEvents()

        class StyleCounter(QObject):
            def __init__(self):
                super().__init__()
                self.count = 0

            def eventFilter(self, obj, event):
                if event.type() == QEvent.Type.StyleChange:
                    self.count += 1
                return False

        counter = StyleCounter()
        bar.installEventFilter(counter)
        _pump(_qt_app, 0.12)
        assert not first.theme_timer.isActive()
        assert counter.count == 0
    finally:
        second._force_close = True
        second.close()
        _qt_app.processEvents()
