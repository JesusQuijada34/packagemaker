# -*- coding: utf-8 -*-
"""La cortina del splash se ve por encima del landing de login.

El splash y el landing son hermanos dentro de ``content_container``. El landing
sube para capturar la interacción, pero si queda por encima de la cortina el
desvanecido no se ve: el splash desaparece de golpe y el landing «salta»
encima, que es el síntoma del issue #17 (R-7e3a1b95).
"""

import os
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def qapp():
    qt = pytest.importorskip("PyQt6.QtWidgets")
    app = qt.QApplication.instance() or qt.QApplication([])
    yield app
    app.processEvents()


def _settle(app, ms=120):
    deadline = time.time() + ms / 1000.0
    while time.time() < deadline:
        app.processEvents()
        time.sleep(0.01)


def _top_at_centre(container):
    return container.childAt(container.rect().center())


def _is_over(widget, container):
    top = _top_at_centre(container)
    return top is widget or (top is not None and widget.isAncestorOf(top))


@pytest.fixture
def window_and_splash(qapp):
    import packagemaker
    from lib.splash_window import IntegratedSplash

    window = packagemaker.PackageTodoGUI()
    window.show()
    splash = IntegratedSplash(parent=window.content_container)
    splash.show_splash()
    window._pm_splash = splash
    _settle(qapp)
    try:
        yield window, splash
    finally:
        try:
            splash.deleteLater()
        except RuntimeError:
            pass
        window.close()
        qapp.processEvents()


def test_show_github_landing_keeps_the_splash_on_top(qapp, window_and_splash):
    window, splash = window_and_splash

    window.show_github_landing()
    _settle(qapp)

    assert window.github_landing.isVisible()
    assert splash.isVisible()
    assert _is_over(splash, window.content_container)


def test_landing_lock_keeps_the_splash_on_top(qapp, window_and_splash):
    window, splash = window_and_splash
    window._ensure_github_landing()

    window._set_landing_lock(True)
    _settle(qapp)

    assert splash.isVisible()
    assert _is_over(splash, window.content_container)


def test_resize_while_landing_is_active_keeps_the_splash_on_top(
    qapp, window_and_splash
):
    window, splash = window_and_splash
    window.show_github_landing()
    _settle(qapp)

    window.resize(1280, 820)
    _settle(qapp, 300)

    assert _is_over(splash, window.content_container)


def test_splash_hides_after_the_curtain_and_reveals_the_landing(
    qapp, window_and_splash
):
    window, splash = window_and_splash
    window.show_github_landing()
    _settle(qapp)

    state = {}
    splash.finished.connect(lambda: state.update(visible=splash.isVisible()))
    splash.finish()
    _settle(qapp, 900)

    assert state.get("visible") is False
    assert window.github_landing.isVisible()
