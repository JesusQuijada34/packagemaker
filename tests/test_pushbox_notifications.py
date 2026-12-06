# -*- coding: utf-8 -*-
"""PushBox: el aviso de progreso no modal de las tareas largas (Q-012).

Comprueba la preferencia, el despachador y que la notificación flotante se
puede actualizar en vivo, igual que el diálogo iOS.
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


@pytest.fixture(autouse=True)
def fresh_notifications():
    """Aísla el gestor global: otras pruebas pueden dejar la cola llena."""
    from lib import notificationSystem

    notificationSystem._notification_manager = None
    yield
    manager = notificationSystem._notification_manager
    if manager is not None:
        manager.queue.clear()
        for widget in list(manager.notifications):
            try:
                widget.close_notification()
            except RuntimeError:
                pass
    notificationSystem._notification_manager = None


@pytest.fixture
def store(tmp_path, monkeypatch):
    from lib import pm_data

    data = pm_data.PMDataStore(tmp_path / "pm.data")
    monkeypatch.setattr(pm_data, "_store", data)
    return data


class TestStylePreference:
    def test_default_is_the_ios_dialog(self, store):
        from lib import pushbox

        assert pushbox.current_style() == pushbox.STYLE_IOS

    def test_an_unknown_value_falls_back_to_the_ios_dialog(self, store):
        from lib import pushbox

        store.set_user("notification_style", "ventana")
        assert pushbox.current_style() == pushbox.STYLE_IOS

    def test_a_stored_pushbox_preference_is_honoured(self, store):
        from lib import pushbox

        store.set_user("notification_style", pushbox.STYLE_PUSHBOX)
        assert pushbox.current_style() == pushbox.STYLE_PUSHBOX


class TestDispatcher:
    def test_the_ios_style_returns_the_dialog(self, qt_app, store):
        from lib import pushbox
        from lib.ios_progress_dialog import IOSProgressDialog

        dialog = pushbox.show_progress(None, "Tarea", "Preparando")
        try:
            assert isinstance(dialog, IOSProgressDialog)
        finally:
            dialog.close()

    def test_the_pushbox_style_returns_an_updatable_notification(self, qt_app, store):
        from lib import pushbox

        store.set_user("notification_style", pushbox.STYLE_PUSHBOX)
        progress = pushbox.show_progress(None, "Tarea", "Preparando")
        assert isinstance(progress, pushbox.PushBoxProgress)

        progress.set_title("Creando")
        progress.set_message("Paso 2")
        progress.set_progress(40, 100)

        widget = progress._widget
        assert widget.title_label.text() == "Creando"
        assert widget.message_label.text() == "Paso 2"
        assert widget.progress_bar.maximum() == 100
        assert widget.progress_bar.value() == 40

        progress.finish()
        assert progress._widget is None


class TestNotificationWidgetUpdates:
    def test_a_marquee_can_switch_to_real_progress(self, qt_app):
        from lib.notificationSystem import notify

        widget = notify("Título", "Mensaje", duration=0, show_progress=True, progress_value=-1)
        try:
            assert widget.progress_bar.maximum() == 0
            widget.set_progress(3, 10)
            assert widget.progress_bar.maximum() == 10
            assert widget.progress_bar.value() == 3
            widget.set_indeterminate(True)
            assert widget.progress_bar.maximum() == 0
            widget.set_title("Otro")
            widget.set_message("Otro mensaje")
            assert widget.title_label.text() == "Otro"
            assert widget.message_label.text() == "Otro mensaje"
        finally:
            widget.close_notification()


class TestSettingsCard:
    def test_the_notifications_card_exposes_the_choice(self, qt_app):
        from lib.settings_panel import SettingsPanel

        panel = SettingsPanel(None, {"notification_style": "pushbox"})
        combo = panel.widgets["conf_notification_style"]
        assert combo.currentData() == "pushbox"

    def test_an_unknown_stored_style_selects_the_ios_dialog(self, qt_app):
        from lib.settings_panel import SettingsPanel

        panel = SettingsPanel(None, {"notification_style": "ventana"})
        combo = panel.widgets["conf_notification_style"]
        assert combo.currentData() == "ios"

    def test_changing_the_choice_schedules_a_save(self, qt_app):
        from lib.settings_panel import SettingsPanel

        panel = SettingsPanel(None, {"notification_style": "ios"})
        changed = []
        panel.settingsChanged.connect(lambda: changed.append(True))
        panel.widgets["conf_notification_style"].setCurrentIndex(1)
        panel.flush_autosave()
        assert changed


class TestHostWiring:
    def test_the_create_flow_uses_the_action_bar_and_persists_the_choice(self):
        text = (ROOT / "packagemaker.py").read_text(encoding="utf-8")
        # Issue #43: la creación ya no abre el diálogo de progreso de PushBox;
        # usa la barra determinada de la action bar, archivo por archivo.
        assert "from lib.pushbox import STYLE_PUSHBOX, normalize_style" in text
        assert "show_progress(" not in text
        assert "set_action_bar_progress(" in text
        assert '"notification_style": self.conf_notification_style.currentData()' in text
