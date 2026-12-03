# -*- coding: utf-8 -*-
"""Apariencia: color de acento y modo de ventana (R-3c8e4b72).

Configuración sólo ofrecía densidad, grosor del indicador y opacidad. El acento
y el modo de ventana se guardaban en ``data/pm.data`` y no había forma de
cambiarlos desde la interfaz; además, ``save_app_config()`` escribía el modo de
ventana por defecto en cada guardado porque el panel no lo aportaba, así que
cualquier preferencia guardada se perdía en el siguiente ajuste.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtGui import QColor  # noqa: E402
from PyQt6.QtWidgets import QApplication, QColorDialog, QComboBox, QPushButton  # noqa: E402

import lib.i18n as i18n  # noqa: E402
from lib import pm_data, settings_panel  # noqa: E402
from lib.design_tokens import ACCENT  # noqa: E402
from lib.window_chrome import DISPLAY_MODE_SPECS  # noqa: E402

_APP = None


def _ensure_app():
    """Qt aborta el proceso si la QApplication se recolecta a mitad de test."""
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication(sys.argv)
    return _APP


@pytest.fixture(scope="session")
def qt_app():
    app = _ensure_app()
    i18n.i18n.initialize(app, "es")
    return app


@pytest.fixture()
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setattr(pm_data, "_data_dir", lambda: tmp_path)
    store = pm_data.PMDataStore(path=tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", store)
    return store


@pytest.fixture()
def window(qt_app, isolated_store):
    import packagemaker as pm

    win = pm.PackageTodoGUI()
    win.page_config
    yield win
    win.close()


def _accent_button(window) -> QPushButton:
    return window.settings_panel.widgets["conf_accent_color"]


class TestAppearanceControls:
    def test_appearance_card_exposes_accent_and_window_mode(self, window):
        widgets = window.settings_panel.widgets
        assert isinstance(widgets["conf_accent_color"], QPushButton)
        assert isinstance(widgets["conf_accent_reset"], QPushButton)
        combo = widgets["conf_display_mode"]
        assert isinstance(combo, QComboBox)
        assert [combo.itemData(i) for i in range(combo.count())] == list(
            DISPLAY_MODE_SPECS
        )

    def test_accent_button_shows_the_saved_colour(self, window, isolated_store):
        isolated_store.set_user("custom_accent_color", "#FF5500")
        window.settings_panel.set_accent_color("#FF5500")
        assert _accent_button(window).text() == "#FF5500"

    def test_sidebar_indicator_width_follows_the_saved_preference(
        self, window, isolated_store
    ):
        import packagemaker as pm

        isolated_store.set_user("sidebar_accent_width", 7)
        window.apply_theme()
        widths = {btn._indicator_width for btn in window._sidebar_btn_keys}
        assert widths == {7}
        assert pm.settings_appearance_state(isolated_store)["accent_width"] == 7

    def test_zero_sidebar_indicator_width_is_preserved_and_applied(
        self, window, isolated_store
    ):
        import packagemaker as pm

        isolated_store.set_user("sidebar_accent_width", 0)
        assert pm.settings_appearance_state(isolated_store)["accent_width"] == 0
        window.apply_theme()
        for btn in window._sidebar_btn_keys:
            assert btn._indicator_width == 0
            btn.setChecked(True)
            btn._set_indicator_progress(1.0)
            assert btn._indicator_rect() is None

    def test_picking_an_accent_saves_and_repaints(self, window, isolated_store, monkeypatch):
        monkeypatch.setattr(
            QColorDialog, "getColor", staticmethod(lambda *a, **k: QColor("#FF5500"))
        )
        window.settings_panel._pick_accent()
        window.settings_panel.flush_autosave()

        assert str(isolated_store.get_user("custom_accent_color")).upper() == "#FF5500"
        assert window.settings_panel.accent_color().upper() == "#FF5500"
        assert _accent_button(window).text() == "#FF5500"
        # El tema se reaplica con el acento nuevo (settings_reapply_plan).
        import packagemaker as pm

        assert pm.get_accent_color().upper() == "#FF5500"

    def test_cancelled_picker_keeps_the_current_accent(self, window, isolated_store, monkeypatch):
        isolated_store.set_user("custom_accent_color", "#123456")
        window.settings_panel.set_accent_color("#123456")
        monkeypatch.setattr(
            QColorDialog, "getColor", staticmethod(lambda *a, **k: QColor())
        )
        window.settings_panel._pick_accent()
        assert window.settings_panel.accent_color().upper() == "#123456"

    def test_reset_returns_to_the_brand_token(self, window, isolated_store):
        isolated_store.set_user("custom_accent_color", "#FF5500")
        window.settings_panel.set_accent_color("#FF5500")

        window.settings_panel._reset_accent()
        window.settings_panel.flush_autosave()

        assert window.settings_panel.accent_color() == ACCENT
        assert _accent_button(window).text() == ACCENT.upper()
        assert str(isolated_store.get_user("custom_accent_color")).upper() == ACCENT.upper()

    def test_compiled_build_locks_the_accent_picker(
        self, qt_app, isolated_store, monkeypatch
    ):
        import packagemaker as pm

        monkeypatch.setattr(settings_panel, "is_compiled_build", lambda: True)
        win = pm.PackageTodoGUI()
        try:
            win.page_config
            assert not _accent_button(win).isEnabled()
            assert not win.settings_panel.widgets["conf_accent_reset"].isEnabled()

            isolated_store.set_user("custom_accent_color", "#00AA00")
            monkeypatch.setattr(
                QColorDialog,
                "getColor",
                staticmethod(lambda *a, **k: QColor("#FF5500")),
            )
            win.settings_panel._pick_accent()
            win.settings_panel.flush_autosave()
            assert str(isolated_store.get_user("custom_accent_color")).upper() == "#00AA00"
        finally:
            win.close()


    def test_accent_and_window_mode_in_the_same_save_apply_both(
        self, window, isolated_store, monkeypatch
    ):
        """Regresión: el modo de ventana cancelaba el repintado del acento."""
        monkeypatch.setattr(
            QColorDialog, "getColor", staticmethod(lambda *a, **k: QColor("#FF5500"))
        )
        combo = window.settings_panel.widgets["conf_display_mode"]
        combo.setCurrentIndex(combo.findData("Mica"))
        window.settings_panel._pick_accent()
        window.settings_panel.flush_autosave()

        assert isolated_store.get_user("display_mode") == "Mica"
        assert window.settings_panel.accent_color().upper() == "#FF5500"
        # ``_accent`` es el acento del tema que aplica ``apply_theme()``.
        assert window.settings_panel._accent.upper() == "#FF5500"


class TestReapplyPlan:
    BASE = {
        "accent": "#0078D4",
        "accent_width": 3,
        "density": "normal",
        "display_mode": "GhostBlur (Cristal)",
        "font_family": "",
    }

    def test_accent_and_mode_together_need_both_passes(self):
        from packagemaker import settings_reapply_plan

        after = dict(self.BASE, accent="#FF5500", display_mode="Mica")
        plan = settings_reapply_plan(self.BASE, after, language_changed=False)
        assert plan["theme"] is True
        assert plan["personalization"] is True

    def test_display_mode_alone_does_not_repaint_the_theme(self):
        from packagemaker import settings_reapply_plan

        after = dict(self.BASE, display_mode="Mica")
        plan = settings_reapply_plan(self.BASE, after, language_changed=False)
        assert plan["theme"] is False
        assert plan["personalization"] is True


class TestWindowMode:
    def test_window_mode_survives_a_save(self, window, isolated_store):
        """Regresión: cualquier guardado devolvía el modo a GhostBlur."""
        combo = window.settings_panel.widgets["conf_display_mode"]
        index = combo.findData("Mica")
        assert index >= 0
        combo.setCurrentIndex(index)
        window.settings_panel.flush_autosave()

        assert isolated_store.get_user("display_mode") == "Mica"
        assert window.settings_panel.display_mode() == "Mica"

    def test_reset_restores_the_default_window_mode(self, window, isolated_store, monkeypatch):
        isolated_store.set_user("display_mode", "Mica")
        window.settings_panel.set_display_mode("Mica")
        assert window.settings_panel.display_mode() == "Mica"

        import packagemaker as pm

        monkeypatch.setattr(
            pm.LeviathanDialog, "launch", staticmethod(lambda *a, **k: 1)
        )
        window._reset_config()

        assert isolated_store.get_user("display_mode") is None
        assert window.settings_panel.display_mode() == pm.DEFAULT_CONFIG["DISPLAY_MODE"]
