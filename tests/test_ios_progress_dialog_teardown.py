# -*- coding: utf-8 -*-
"""Cierre seguro del diálogo de progreso iOS (R-6f2b9d41).

``WipeWindow.apply()`` instala un filtro de eventos sobre el diálogo. Al
destruir el constructor del desenfoque sin retirar el filtro, el siguiente
evento de pintura llamaba a un objeto C++ eliminado y Qt abortaba el proceso.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture
def qt_app():
    QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield app
    app.processEvents()


def _wipe_window_class():
    try:
        from lib import leviathan_bridge

        return leviathan_bridge.attribute("WipeWindow")
    except Exception:
        return None


def test_teardown_detaches_the_blur_filter_before_deleting_it(qt_app):
    from lib.ios_progress_dialog import IOSProgressDialog

    if _wipe_window_class() is None:
        pytest.skip("leviathan_ui no está instalado")

    dialog = IOSProgressDialog(None, "Tarea")
    dialog.show()
    qt_app.processEvents()
    builder = dialog._blur_builder
    if builder is None:
        pytest.skip("el entorno no aplicó el desenfoque")

    removed = []
    original = dialog.removeEventFilter

    def spy(obj):
        removed.append(obj)
        return original(obj)

    dialog.removeEventFilter = spy
    dialog.close()

    assert builder in removed


def test_closing_leaves_no_effect_children(qt_app):
    from PyQt6.QtCore import QEvent

    from lib.ios_progress_dialog import IOSProgressDialog

    wipe = _wipe_window_class()
    if wipe is None:
        pytest.skip("leviathan_ui no está instalado")

    dialog = IOSProgressDialog(None, "Tarea")
    dialog.show()
    qt_app.processEvents()
    dialog.close()
    qt_app.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    assert not [child for child in dialog.children() if isinstance(child, wipe)]
