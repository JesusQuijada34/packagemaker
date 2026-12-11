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


class _FakeScreen:
    def __init__(self, width, height):
        from PyQt6.QtCore import QRect

        self._rect = QRect(0, 0, width, height)

    def geometry(self):
        return self._rect

    def availableGeometry(self):
        return self._rect


def _use_tall_screen(monkeypatch):
    """Pantalla donde caben las cinco tarjetas: la sexta espera en la cola."""
    from PyQt6.QtWidgets import QApplication

    screen = _FakeScreen(1920, 1080)
    monkeypatch.setattr(QApplication, "primaryScreen", staticmethod(lambda: screen))


class TestQueuedProgress:
    """Un progreso encolado no debe aparecer ya terminado (ciclo 206)."""

    def test_a_queued_progress_is_discarded_when_the_task_ends(
        self, qt_app, monkeypatch
    ):
        from PyQt6.QtTest import QTest

        from lib import notificationSystem, pushbox

        _use_tall_screen(monkeypatch)
        manager = notificationSystem.get_notification_manager()
        for index in range(manager.MAX_NOTIFICATIONS):
            assert manager.notify(f"Aviso {index}", "mensaje", duration=0) is not None

        progress = pushbox.PushBoxProgress(None, "Compilando", "trabajo")
        assert progress._widget is None, "la bandeja llena debía encolarlo"
        assert [data.tag for data in manager.queue] == [progress._tag]

        progress.finish()
        assert manager.queue == []

        manager._on_notification_closed(manager.notifications[0])
        QTest.qWait(300)
        titles = [notification.data.title for notification in manager.notifications]
        assert "Compilando" not in titles

    def test_a_task_that_ends_after_the_slot_is_scheduled_is_not_shown(
        self, qt_app, monkeypatch
    ):
        """El cierre ya sacó el aviso de la cola; retirarlo debe impedir mostrarlo."""
        from PyQt6.QtTest import QTest

        from lib import notificationSystem, pushbox

        _use_tall_screen(monkeypatch)
        manager = notificationSystem.get_notification_manager()
        for index in range(manager.MAX_NOTIFICATIONS):
            assert manager.notify(f"Aviso {index}", "mensaje", duration=0) is not None

        progress = pushbox.PushBoxProgress(None, "Compilando", "trabajo")
        assert progress._widget is None, "la bandeja llena debía encolarlo"

        # El cierre programa el siguiente aviso para dentro de 100 ms; la
        # entrada sigue en la cola hasta que vence el temporizador.
        manager._on_notification_closed(manager.notifications[0])
        assert [data.tag for data in manager.queue] == [progress._tag]

        # La tarea termina antes de que venza ese temporizador.
        progress.finish()
        QTest.qWait(300)
        titles = [notification.data.title for notification in manager.notifications]
        assert "Compilando" not in titles

    def test_a_visible_progress_still_closes_normally(self, qt_app, monkeypatch):
        from PyQt6.QtTest import QTest

        from lib import notificationSystem, pushbox

        _use_tall_screen(monkeypatch)
        manager = notificationSystem.get_notification_manager()
        progress = pushbox.PushBoxProgress(None, "Compilando", "trabajo")
        assert progress._widget is not None
        assert progress._widget in manager.notifications

        progress.finish()
        QTest.qWait(400)
        titles = [notification.data.title for notification in manager.notifications]
        assert "Compilando" not in titles

    def test_dismiss_tag_closes_the_visible_notification(self, qt_app):
        from PyQt6.QtTest import QTest

        from lib import notificationSystem

        manager = notificationSystem.get_notification_manager()
        widget = manager.notify("Tarea", "mensaje", duration=0, tag="tarea-1")
        assert widget is not None
        assert manager.dismiss_tag("tarea-1") == 1
        QTest.qWait(400)
        assert widget not in manager.notifications

    def test_dismiss_tag_without_a_tag_does_nothing(self, qt_app):
        from lib import notificationSystem

        manager = notificationSystem.get_notification_manager()
        manager.notify("Tarea", "mensaje", duration=0)
        assert manager.dismiss_tag("") == 0
        assert manager.dismiss_tag(None) == 0
