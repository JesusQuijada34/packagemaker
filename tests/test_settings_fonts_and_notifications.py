# -*- coding: utf-8 -*-
"""Fase 3.3: fuente manual y notificaciones nativas.

Cubre con código real las dos piezas que el panel de tarjetas ya exponía pero
que no llegaban al usuario: la fuente elegida a mano no se guardaba ni se
aplicaba, y el ajuste de notificaciones no cambiaba el canal de los avisos.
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


@pytest.fixture
def store(tmp_path, monkeypatch):
    from lib import pm_data

    data = pm_data.PMDataStore(tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", data)
    return data


class TestManualFontSelection:
    def test_panel_lists_the_automatic_option_and_the_cache(self, qt_app):
        from lib.settings_panel import SettingsPanel

        panel = SettingsPanel(None, {"ui_font_family": ""})
        assert "" in panel._font_rows
        assert panel._font_rows[""].is_checked()

    def test_choosing_a_font_marks_only_that_row(self, qt_app):
        from lib.settings_panel import SettingsPanel

        panel = SettingsPanel(None, {"ui_font_family": ""})
        families = [key for key in panel._font_rows if key]
        if not families:
            pytest.skip("no hay fuentes en caché")
        chosen = []
        panel.fontChosen.connect(chosen.append)
        panel._font_rows[families[0]].chosen.emit(families[0])
        assert chosen == [families[0]]
        assert panel._font_rows[families[0]].is_checked()
        assert not panel._font_rows[""].is_checked()

    def test_entrypoint_persists_and_applies_the_choice(self):
        text = (ROOT / "packagemaker.py").read_text(encoding="utf-8")
        assert "fontChosen.connect(self._on_font_family_chosen)" in text
        start = text.index("def _on_font_family_chosen")
        body = text[start : text.index("def _on_config_language_changed")]
        assert 'set_user("ui_font_family"' in body
        assert "app.setFont(font)" in body

    def test_app_font_honours_the_stored_family(self, qt_app, store):
        import packagemaker as pm

        store.set_user("ui_font_family", "")
        automatic = pm.app_font()
        assert automatic is not None
        # Una familia inexistente cae al aspecto automático en vez de dejar la
        # interfaz con una tipografía que no existe en la máquina.
        store.set_user("ui_font_family", "Familia Que No Existe 12345")
        assert pm.app_font().family() == automatic.family()

    def test_the_qss_font_stack_follows_the_chosen_family(self):
        from lib import design_tokens

        previous = design_tokens.FONT_STACK
        try:
            design_tokens.set_ui_font_family("Inter")
            assert design_tokens.FONT_STACK.startswith("'Inter',")
            assert "'Inter'," in design_tokens.input_qss()
            design_tokens.set_ui_font_family("")
            assert design_tokens.FONT_STACK == design_tokens.DEFAULT_FONT_STACK
        finally:
            design_tokens.FONT_STACK = previous

    def test_the_font_family_is_sanitised_before_entering_qss(self):
        from lib import design_tokens

        previous = design_tokens.FONT_STACK
        try:
            design_tokens.set_ui_font_family("Mala',sans-serif; color:red")
            assert ";" not in design_tokens.FONT_STACK
            assert "color:red" not in design_tokens.FONT_STACK
        finally:
            design_tokens.FONT_STACK = previous

    def test_the_theme_setter_updates_tokens_and_inline_styles(self):
        from lib import design_tokens, fluent_theme

        previous_tokens = design_tokens.FONT_STACK
        previous_theme = fluent_theme.FONT_STACK
        previous_inline = dict(fluent_theme.INLINE_STYLES)
        try:
            fluent_theme.set_ui_font_family("Inter")
            assert design_tokens.FONT_STACK.startswith("'Inter',")
            assert fluent_theme.FONT_STACK.startswith("'Inter',")
            assert any("'Inter'," in value for value in fluent_theme.INLINE_STYLES.values())
        finally:
            design_tokens.FONT_STACK = previous_tokens
            fluent_theme.FONT_STACK = previous_theme
            fluent_theme.INLINE_STYLES.clear()
            fluent_theme.INLINE_STYLES.update(previous_inline)

    def test_the_entrypoint_rebuilds_the_stylesheets_immediately(self):
        text = (ROOT / "packagemaker.py").read_text(encoding="utf-8")
        start = text.index("def _on_font_family_chosen")
        body = text[start : text.index("def _on_config_language_changed")]
        assert "set_ui_font_family" in body
        assert "apply_global_stylesheet" in body
        assert "restyle_themed_widgets" in body


class TestNativeNotifications:
    def test_reporter_uses_the_notifier_when_it_answers(self):
        from lib.report import Reporter

        shown = []
        dialogs = []

        class Bar:
            def showMessage(self, text):
                shown.append(text)

        reporter = Reporter(
            status_bar=Bar(),
            dialog_launcher=lambda *a, **k: dialogs.append((a, k)),
            notifier=lambda mode, title, message: shown.append((mode, title)) or True,
        )
        reporter.error("Fallo", "no se pudo compilar")

        assert dialogs == []
        assert shown[-1] == ("error", "Fallo")

    def test_reporter_falls_back_to_the_dialog(self):
        from lib.report import Reporter

        dialogs = []
        reporter = Reporter(
            dialog_launcher=lambda parent, title, message, mode="info": dialogs.append(
                (title, message, mode)
            ),
            notifier=lambda *a: False,
        )
        reporter.error("Fallo", "no se pudo compilar")
        assert dialogs == [("Fallo", "no se pudo compilar", "error")]

    def test_notifications_setting_controls_the_channel(self, qt_app, store):
        import packagemaker as pm

        calls = []
        monkeypatch_target = pm.PackageTodoGUI._notify_user
        store.set_user("notifications_enabled", False)
        store.set_user("notification_style", "pushbox")
        assert monkeypatch_target(object(), "error", "Fallo", "detalle") is False
        store.set_user("notifications_enabled", True)

        import lib.notificationSystem as notifications

        manager = notifications.get_notification_manager()
        original = manager.notify
        manager.notify = lambda *a, **k: calls.append((a, k))
        try:
            delivered = monkeypatch_target(object(), "error", "Fallo", "detalle")
        finally:
            manager.notify = original

        assert delivered is True
        assert calls and calls[0][0][:2] == ("Fallo", "detalle")

    def test_the_ios_style_keeps_the_modal_channel(self, qt_app, store):
        import packagemaker as pm

        store.set_user("notifications_enabled", True)
        store.set_user("notification_style", "ios")
        assert pm.PackageTodoGUI._notify_user(
            object(), "error", "Fallo", "detalle"
        ) is False

    def test_forced_update_notice_ignores_the_style(self, qt_app, store):
        import packagemaker as pm
        import lib.notificationSystem as notifications

        store.set_user("notifications_enabled", False)
        store.set_user("notification_style", "ios")
        calls = []
        manager = notifications.get_notification_manager()
        original = manager.notify
        manager.notify = lambda *a, **k: calls.append((a, k))
        try:
            delivered = pm.PackageTodoGUI._notify_user(
                object(), "info", "Actualización", "nuevo commit", force=True
            )
        finally:
            manager.notify = original
        assert delivered is True
        assert calls
