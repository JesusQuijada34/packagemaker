# -*- coding: utf-8 -*-
"""La comprobación de parches bloquea los controles y enciende la barra."""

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


def test_panel_locks_updates_card_while_checking(qt_app):
    from lib.settings_panel import SettingsPanel

    panel = SettingsPanel(None, {})
    panel.set_self_update_available(True)
    panel.set_patch_checking(True)
    for key in SettingsPanel._PATCH_CHECK_LOCKED:
        assert not panel.widgets[key].isEnabled(), key
    assert panel.widgets["conf_patch_status"].text()


def test_panel_restores_controls_but_not_the_update_button(qt_app):
    from lib.settings_panel import SettingsPanel

    panel = SettingsPanel(None, {})
    panel.set_patch_checking(True)
    panel.set_patch_checking(False)
    assert panel.widgets["conf_patch_check_now"].isEnabled()
    assert panel.widgets["conf_patch_check"].isEnabled()
    # «Actualizar ahora» sólo lo reactiva set_self_update_available.
    assert not panel.widgets["conf_patch_update"].isEnabled()
    panel.set_self_update_available(True)
    assert panel.widgets["conf_patch_update"].isEnabled()


def test_manual_check_turns_the_action_bar_busy_and_releases_it():
    src = (ROOT / "packagemaker.py").read_text(encoding="utf-8")
    assert "show_progress=True" in src
    assert '_set_page_busy(checking, "patch-check")' in src
    # el resultado siempre libera el bloqueo
    assert "self._set_patch_checking(False)" in src
