# -*- coding: utf-8 -*-
"""Issue #60: tarjeta Actualizaciones, intervalo real y carpetas de datos.

Cubre con código real:

- el aviso de parches ya no anuncia un intervalo fijo: sale de
  ``patch_watch`` y cambia con el modo en vivo;
- los controles de parches viven en su propia tarjeta y no en «Notificaciones
  y avisos»;
- la tarjeta «Carpetas y datos» abre las rutas y la documentación de
  extensiones;
- el icono de fuentes es un SVG propio.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication, QCheckBox, QPushButton  # noqa: E402

import lib.i18n as i18n  # noqa: E402
from lib import pm_data  # noqa: E402

_APP = None


def _ensure_app():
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
def panel(qt_app, isolated_store):
    from lib.settings_panel import SettingsPanel

    return SettingsPanel(None, {"base_dir": str(ROOT), "live_mode": True})


# --- intervalo real ---------------------------------------------------------
class TestPatchInterval:
    def test_live_mode_uses_two_minutes(self):
        from lib import patch_watch

        assert patch_watch.interval_label(True) == "2 min"
        assert patch_watch.interval_label(False) == "6 h"

    def test_format_interval_rounds_and_uses_hours(self):
        from lib import patch_watch

        assert patch_watch.format_interval(90) == "2 min"
        assert patch_watch.format_interval(3600) == "1 h"
        assert patch_watch.format_interval(5400) == "1.5 h"

    def test_hint_follows_the_live_mode_checkbox(self, panel):
        live = panel.widgets["conf_live_mode"]
        hint = panel.widgets["conf_patch_hint"]
        assert live.isChecked()
        assert "2 min" in hint.text()
        live.setChecked(False)
        assert "6 h" in hint.text()
        assert "2 min" not in hint.text()

    def test_hint_has_no_hardcoded_six_hour_only_text(self):
        source = json.loads((ROOT / "lang" / "es.json").read_text(encoding="utf-8"))
        hint = source["config"]["patch_check_hint"]
        assert "{interval}" in hint
        assert "cada 6 h" not in hint


# --- tarjetas ---------------------------------------------------------------
class TestSettingsCards:
    def test_updates_card_is_independent_from_notifications(self, panel):
        assert "updates" in panel._cards
        updates = panel._pages["updates"].findChildren(QCheckBox)
        assert panel.widgets["conf_patch_check"] in updates
        assert panel.widgets["conf_live_mode"] in updates
        notices = panel._pages["notifications"].findChildren(QCheckBox)
        assert panel.widgets["conf_patch_check"] not in notices
        assert panel.widgets["conf_live_mode"] not in notices

    def test_card_order_groups_the_pages(self, panel):
        keys = list(panel._cards)
        assert keys.index("notifications") < keys.index("fonts")
        assert keys.index("fonts") < keys.index("updates") < keys.index("network")
        assert keys.index("network") < keys.index("privacy")
        assert keys.index("privacy") < keys.index("aide") < keys.index("addons")

    def test_root_page_shows_group_captions(self, panel):
        texts = [caption.text() for caption in panel.root_page.sections()]
        assert texts == [
            i18n.tr("config.group_general").upper(),
            i18n.tr("config.group_interface").upper(),
            i18n.tr("config.group_updates").upper(),
            i18n.tr("config.group_advanced").upper(),
        ]

    def test_paths_card_lists_data_projects_and_addons(self, panel):
        assert "paths" in panel._cards
        assert panel.widgets["conf_paths_data"].text()
        assert panel.widgets["conf_paths_projects"].text() == str(ROOT)
        assert panel.widgets["conf_paths_addons"].text()

    def test_paths_buttons_open_the_real_folders(self, panel, monkeypatch):
        import lib.settings_panel as settings_panel

        opened = []
        monkeypatch.setattr(settings_panel, "open_local_path", opened.append)
        for key in ("conf_open_projects", "conf_open_data", "conf_open_addons"):
            panel.widgets[key].click()
        assert len(opened) == 3
        assert str(ROOT) in opened

    def test_docs_button_opens_the_extension_guide(self, panel, monkeypatch):
        import lib.settings_panel as settings_panel

        opened = []
        monkeypatch.setattr(settings_panel, "open_local_path", opened.append)
        panel.widgets["conf_addons_docs"].click()
        assert opened and opened[0].name == "sidebar_extensions.md"

    def test_extension_guide_exists(self):
        guide = ROOT / "docs" / "sidebar_extensions.md"
        assert guide.is_file()
        assert "builder" in guide.read_text(encoding="utf-8")


# --- icono de fuentes -------------------------------------------------------
class TestFontIcon:
    def test_icon_is_declared_and_renders(self, qt_app):
        from lib import app_icons

        assert "font" in app_icons.ICONS_SVG
        icon = app_icons.get_icon("font", 20)
        assert icon is not None and not icon.isNull()

    def test_fonts_card_uses_the_font_icon(self, panel):
        pixmap = panel._cards["fonts"].icon_lbl.pixmap()
        assert pixmap is not None and not pixmap.isNull()


# --- preferencia de arranque ------------------------------------------------
class TestStartupPreference:
    def test_default_is_enabled(self):
        assert pm_data.DEFAULT_USER["patch_check_on_startup"] is True

    def test_checkbox_exists_and_is_collected(self, qt_app, isolated_store):
        import packagemaker as pm

        window = pm.PackageTodoGUI()
        try:
            window.page_config
            assert isinstance(window.conf_patch_check_on_startup, QCheckBox)
            assert window.conf_patch_check_on_startup.isChecked()
            window.conf_patch_check_on_startup.setChecked(False)
            values = window._collect_user_settings_from_form()
            assert values["patch_check_on_startup"] is False
        finally:
            window.close()
            qt_app.processEvents()

    def test_startup_respects_the_preference(self, qt_app, isolated_store, monkeypatch):
        import packagemaker as pm

        isolated_store.set_user("patch_check_on_startup", False)
        isolated_store.save()
        calls = []
        monkeypatch.setattr(
            pm.PackageTodoGUI,
            "_start_patch_watch",
            lambda self, force=False, enabled=None: calls.append(force),
        )
        window = pm.PackageTodoGUI()
        try:
            window.page_config
            assert calls and calls[0] is False
        finally:
            window.close()
            qt_app.processEvents()


# --- i18n -------------------------------------------------------------------
class TestNewKeysAreTranslated:
    NEW_KEYS = (
        "config.group_general",
        "config.group_interface",
        "config.group_updates",
        "config.group_advanced",
        "config.section_updates",
        "config.section_updates_hint",
        "config.section_paths",
        "config.section_paths_hint",
        "config.paths_data",
        "config.paths_addons",
        "config.open_projects_dir",
        "config.open_data_dir",
        "config.open_addons_dir",
        "config.addons_docs",
        "config.patch_check_on_startup",
        "config.patch_check_hint",
    )

    @staticmethod
    def _catalog(code):
        data = json.loads((ROOT / "lang" / f"{code}.json").read_text(encoding="utf-8"))
        return data["config"]

    def test_every_catalog_has_the_new_keys(self):
        for code in ("es", "en", "fr", "de", "it", "pt", "nl", "pl", "tr", "ru", "ja", "ko", "zh", "ar"):
            catalog = self._catalog(code)
            for key in self.NEW_KEYS:
                short = key.split(".", 1)[1]
                assert short in catalog, f"{code} carece de {key}"

    def test_other_languages_are_not_english_copies(self):
        english = self._catalog("en")
        for code in ("fr", "de", "it", "pt", "nl", "pl", "tr", "ru", "ja", "ko", "zh", "ar"):
            catalog = self._catalog(code)
            for key in self.NEW_KEYS:
                short = key.split(".", 1)[1]
                assert catalog[short] != english[short], f"{code}:{key} sigue en inglés"

    def test_hint_keeps_the_interval_placeholder(self):
        for code in ("fr", "de", "it", "pt", "nl", "pl", "tr", "ru", "ja", "ko", "zh", "ar"):
            assert "{interval}" in self._catalog(code)["patch_check_hint"]
