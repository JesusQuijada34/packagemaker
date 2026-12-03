# -*- coding: utf-8 -*-
"""«Modo táctil» surte efecto al guardarlo (R-1a6f9c42).

`setup_touch_gestures()` sólo se ejecutaba al construir la ventana, así que
marcar «Modo táctil» en Configuración → Notificaciones y avisos no activaba el
gesto de deslizar hasta reiniciar la aplicación, y no había ningún aviso de
reinicio. Desmarcarlo tampoco lo desactivaba.
"""

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app
    app.processEvents()


@pytest.fixture
def isolated_store(tmp_path, monkeypatch):
    from lib import pm_data

    monkeypatch.setattr(pm_data, "_data_dir", lambda: tmp_path)
    store = pm_data.PMDataStore(path=tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", store)
    return store


@pytest.fixture
def gesture_calls(monkeypatch):
    """Registra las llamadas reales a ``grabGesture``/``ungrabGesture``."""
    import packagemaker as pm

    calls = {"grab": [], "ungrab": []}
    monkeypatch.setattr(
        pm.PackageTodoGUI,
        "grabGesture",
        lambda self, gesture, *a, **k: calls["grab"].append(gesture),
    )
    monkeypatch.setattr(
        pm.PackageTodoGUI,
        "ungrabGesture",
        lambda self, gesture, *a, **k: calls["ungrab"].append(gesture),
    )
    return calls


@pytest.fixture
def window(qapp, isolated_store, gesture_calls):
    import packagemaker as pm

    win = pm.PackageTodoGUI()
    win.page_config  # las páginas se construyen al abrirlas (R-6d1e4a83)
    gesture_calls["grab"].clear()
    gesture_calls["ungrab"].clear()
    yield win
    win.close()
    qapp.processEvents()


def test_setup_grabs_the_swipe_gesture_when_enabled(
    qapp, isolated_store, gesture_calls
):
    import packagemaker as pm

    isolated_store.set_user("touch_mode", True)
    win = pm.PackageTodoGUI()
    try:
        gesture_calls["grab"].clear()
        win.setup_touch_gestures()
        assert gesture_calls["grab"] == [Qt.GestureType.SwipeGesture]
        assert gesture_calls["ungrab"] == []
    finally:
        win.close()
        qapp.processEvents()


def test_setup_does_not_grab_when_disabled(qapp, isolated_store, gesture_calls):
    import packagemaker as pm

    isolated_store.set_user("touch_mode", False)
    win = pm.PackageTodoGUI()
    try:
        gesture_calls["grab"].clear()
        win.setup_touch_gestures()
        assert gesture_calls["grab"] == []
    finally:
        win.close()
        qapp.processEvents()


def test_apply_touch_mode_ungrabs_when_disabled(window, gesture_calls):
    window.apply_touch_mode(True)
    assert gesture_calls["grab"] == [Qt.GestureType.SwipeGesture]

    window.apply_touch_mode(False)
    assert gesture_calls["ungrab"] == [Qt.GestureType.SwipeGesture]


def test_enabling_touch_mode_takes_effect_on_save(
    qapp, window, isolated_store, gesture_calls
):
    assert isolated_store.get_user("touch_mode", False) is False
    window.conf_touch_mode.setChecked(True)
    qapp.processEvents()

    window._save_app_config_compact(quiet=True)
    qapp.processEvents()

    assert isolated_store.get_user("touch_mode", False) is True
    assert Qt.GestureType.SwipeGesture in gesture_calls["grab"]


def test_disabling_touch_mode_takes_effect_on_save(
    qapp, window, isolated_store, gesture_calls
):
    window.apply_touch_mode(True)
    isolated_store.set_user("touch_mode", True)
    gesture_calls["ungrab"].clear()

    window.conf_touch_mode.setChecked(False)
    qapp.processEvents()
    window._save_app_config_compact(quiet=True)
    qapp.processEvents()

    assert isolated_store.get_user("touch_mode", False) is False
    assert Qt.GestureType.SwipeGesture in gesture_calls["ungrab"]


def test_saving_another_setting_keeps_the_gesture_state(
    qapp, window, gesture_calls
):
    slider = window.conf_sidebar_accent_slider
    slider.setValue(5 if slider.value() != 5 else 4)
    qapp.processEvents()

    window._save_app_config_compact(quiet=True)
    qapp.processEvents()

    assert gesture_calls["grab"] == []
    assert gesture_calls["ungrab"] == []
