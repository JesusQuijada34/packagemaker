# -*- coding: utf-8 -*-
"""Vigilancia de parches en la ventana real (Q-013/F-006, primera etapa).

Comprueba el cableado: la tarjeta de Configuración, el guardado del ajuste, el
hilo daemon que no bloquea la interfaz y el aviso en la barra de estado. La
red se sustituye por un ``check_for_update`` falso: estos tests nunca salen del
equipo.
"""

import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication, QCheckBox, QLabel, QPushButton  # noqa: E402

import lib.i18n as i18n  # noqa: E402
from lib import patch_watch, pm_data  # noqa: E402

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
def window(qt_app, isolated_store, monkeypatch):
    # El conftest desactiva la vigilancia para toda la suite; aquí se prueba,
    # así que se quita el interruptor y se sustituye la red.
    monkeypatch.delenv(patch_watch.DISABLE_ENV, raising=False)
    # El arranque consulta siempre (force=True) y su hilo competiría con el que
    # lanza cada test, así que se apaga el ajuste sólo durante la construcción.
    # La red se sustituye por un estado fijo.
    monkeypatch.setattr(patch_watch, "should_check", lambda *a, **k: False)
    monkeypatch.setattr(patch_watch, "should_check_seconds", lambda *a, **k: False)
    monkeypatch.setattr(
        patch_watch,
        "check_for_update",
        lambda **kwargs: _status(patch_watch.STATUS_UP_TO_DATE),
    )
    import packagemaker as pm

    isolated_store.set_user("patch_check_enabled", False)
    win = pm.PackageTodoGUI()
    isolated_store.set_user("patch_check_enabled", True)
    win.page_config  # las páginas se construyen al abrirlas (R-6d1e4a83)
    yield win
    win.close()
    qt_app.processEvents()


def _status(kind, **kwargs):
    return patch_watch.PatchStatus(kind, **kwargs)


def _pump(app, seconds=0.3):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)


def test_card_exposes_the_patch_controls(window):
    assert isinstance(window.conf_patch_check, QCheckBox)
    assert isinstance(window.conf_patch_status, QLabel)
    button = window.settings_panel.widgets["conf_patch_check_now"]
    assert isinstance(button, QPushButton)
    assert button.text()
    # Activado por defecto: el propietario pidió el aviso en segundo plano.
    assert window.conf_patch_check.isChecked() is True


def test_toggle_is_saved_with_the_rest_of_the_settings(window, isolated_store):
    window.conf_patch_check.setChecked(False)
    values = window._collect_user_settings_from_form()
    assert values["patch_check_enabled"] is False
    window._save_app_config_compact(quiet=True)
    assert isolated_store.get_user("patch_check_enabled") is False


def test_manual_check_updates_the_card_and_the_status_bar(window, monkeypatch):
    monkeypatch.setattr(
        patch_watch,
        "check_for_update",
        lambda **kwargs: _status(
            patch_watch.STATUS_AVAILABLE,
            local="1" * 40,
            remote="abcdef1234",
            message="fix: parche de seguridad",
        ),
    )
    window._check_patches_now()
    window._patch_thread.join(timeout=5)
    _pump(_ensure_app())

    assert window._patch_status.kind == patch_watch.STATUS_AVAILABLE
    assert "abcdef1" in window.conf_patch_status.text()
    assert "parche de seguridad" in window.conf_patch_status.text()
    assert window.status_bar.currentMessage()


def test_patch_available_uses_the_notification_when_enabled(window, monkeypatch):
    calls = []
    monkeypatch.setattr(window, "_notify_user", lambda *a, **k: calls.append(a) or True)
    window._on_patch_checked(
        _status(patch_watch.STATUS_AVAILABLE, remote="f" * 40, message="fix: algo")
    )
    assert calls and calls[0][0] == "info"

    calls.clear()
    window._on_patch_checked(_status(patch_watch.STATUS_UP_TO_DATE, remote="f" * 40))
    assert calls == []


def test_startup_check_respects_the_interval(window, monkeypatch):
    monkeypatch.setattr(patch_watch, "should_check", lambda *a, **k: False)
    monkeypatch.setattr(patch_watch, "should_check_seconds", lambda *a, **k: False)
    window._patch_thread = None
    window._start_patch_watch()
    assert window._patch_thread is None


def test_watch_rechecks_on_a_timer_without_user_action(window, monkeypatch):
    """La consulta no puede depender del arranque: una ventana abierta debe
    volver a preguntar sola para poder avisar de commits nuevos."""
    timer = getattr(window, "_patch_timer", None)
    assert isinstance(timer, QTimer)
    assert timer.isActive()
    assert 0 < timer.interval() <= patch_watch.DEFAULT_INTERVAL_HOURS * 3600 * 1000

    calls = []
    monkeypatch.setattr(patch_watch, "should_check", lambda *a, **k: True)
    monkeypatch.setattr(patch_watch, "should_check_seconds", lambda *a, **k: True)
    monkeypatch.setattr(
        patch_watch,
        "check_for_update",
        lambda **kwargs: calls.append(kwargs)
        or _status(patch_watch.STATUS_UP_TO_DATE),
    )
    window._patch_thread = None
    timer.timeout.emit()
    assert window._patch_thread is not None
    window._patch_thread.join(timeout=5)
    _pump(_ensure_app())
    assert calls, "el tick del temporizador debe volver a consultar el repositorio"


def test_environment_switch_blocks_every_check(window, monkeypatch):
    monkeypatch.setenv(patch_watch.DISABLE_ENV, "0")
    window._patch_thread = None
    window._start_patch_watch(force=True)
    assert window._patch_thread is None


def test_worker_never_raises_on_unexpected_errors(window, monkeypatch):
    def boom(**kwargs):
        raise RuntimeError("fallo inesperado")

    monkeypatch.setattr(patch_watch, "check_for_update", boom)
    window._patch_watch_worker(True, "unrestricted")
    _pump(_ensure_app())
    assert window._patch_status.kind == patch_watch.STATUS_OFFLINE
    assert "fallo inesperado" in window._patch_status.detail


def test_status_text_is_translated(window):
    i18n.i18n.load_translation("es")
    spanish = window._patch_status_text(_status(patch_watch.STATUS_UP_TO_DATE))
    i18n.i18n.load_translation("en")
    english = window._patch_status_text(_status(patch_watch.STATUS_UP_TO_DATE))
    i18n.i18n.load_translation("es")
    assert spanish and english and spanish != english

    available = window._patch_status_text(
        _status(patch_watch.STATUS_AVAILABLE, remote="0123456789", message="fix: x")
    )
    assert "0123456" in available and "fix: x" in available
    assert window._patch_status_text(_status(patch_watch.STATUS_METERED))


def test_language_switch_rebuilds_the_patch_status(window, monkeypatch):
    window._on_patch_checked(_status(patch_watch.STATUS_UP_TO_DATE))
    i18n.i18n.load_translation("es")
    window.apply_ui_language()
    spanish = window.conf_patch_status.text()
    i18n.i18n.load_translation("en")
    window.apply_ui_language()
    english = window.conf_patch_status.text()
    i18n.i18n.load_translation("es")
    window.apply_ui_language()
    assert spanish != english


def test_self_update_button_only_enables_when_the_host_allows_it(window):
    """Q-041: «Actualizar ahora» nace apagado y lo enciende el anfitrión."""
    button = window.settings_panel.widgets["conf_patch_update"]
    assert isinstance(button, QPushButton)
    assert button.text()
    assert button.isEnabled() is False
    window.settings_panel.set_self_update_available(True)
    assert button.isEnabled() is True
    window.settings_panel.set_self_update_available(False)
    assert button.isEnabled() is False


def test_finished_self_update_marks_the_patch_as_applied(window):
    from lib import self_update

    window._on_patch_checked(
        _status(patch_watch.STATUS_AVAILABLE, local="a" * 40, remote="b" * 40)
    )
    window._on_self_update_finished(
        self_update.Result(True, previous="a" * 40, current="b" * 40)
    )

    assert window._patch_status.kind == patch_watch.STATUS_UP_TO_DATE
    assert "bbbbbbb" in window.status_bar.currentMessage()
    assert window.conf_patch_status.text() == window._patch_status_text(
        window._patch_status
    )


def test_restart_after_update_spawns_the_supervisor(window, monkeypatch):
    """R-5b7c2e19: el supervisor espera a este proceso y relanza la aplicación."""
    import packagemaker as pm
    from lib import update_supervisor

    calls = {}
    monkeypatch.setattr(update_supervisor, "restart_enabled", lambda: True)
    monkeypatch.setattr(
        update_supervisor,
        "spawn_restart",
        lambda **kwargs: calls.update(kwargs) or object(),
    )
    monkeypatch.setattr(
        pm, "QApplication", type("FakeApp", (), {"instance": staticmethod(lambda: None)})
    )

    assert window._restart_after_update() == "started"
    assert calls["wait_pid"] == os.getpid()


def test_restart_after_update_does_not_interrupt_a_running_build(window, monkeypatch):
    """Un reinicio durante el empaquetado tiraría el build en curso."""
    from lib import update_supervisor

    calls = []
    monkeypatch.setattr(update_supervisor, "restart_enabled", lambda: True)
    monkeypatch.setattr(
        update_supervisor, "spawn_restart", lambda **kwargs: calls.append(kwargs)
    )
    fake_thread = type("FakeThread", (), {"isRunning": lambda self: True})()
    monkeypatch.setattr(window, "build_thread", fake_thread, raising=False)

    assert window._restart_after_update() == "build"
    assert calls == []


def test_restart_after_update_reports_when_it_cannot_restart(window, monkeypatch):
    """Sin reinicio automático, el aviso ya pide reiniciar a mano."""
    from lib import update_supervisor

    calls = []
    monkeypatch.setattr(update_supervisor, "restart_enabled", lambda: False)
    monkeypatch.setattr(
        update_supervisor, "spawn_restart", lambda **kwargs: calls.append(kwargs)
    )

    assert window._restart_after_update() == "manual"
    assert calls == []


def test_finished_self_update_restarts_only_when_the_commit_changed(window, monkeypatch):
    from lib import self_update

    calls = []
    monkeypatch.setattr(
        window, "_restart_after_update", lambda: calls.append(True) or "started"
    )

    window._on_self_update_finished(
        self_update.Result(True, previous="a" * 40, current="b" * 40)
    )
    assert calls == [True]

    calls.clear()
    window._on_self_update_finished(
        self_update.Result(True, previous="b" * 40, current="b" * 40)
    )
    assert calls == []


def test_finished_self_update_asks_to_restart_after_the_build(window, monkeypatch):
    """El aviso no puede decir que la app se reinició si el build lo impidió."""
    from lib import self_update

    monkeypatch.setattr(window, "_restart_after_update", lambda: "build")

    window._on_self_update_finished(
        self_update.Result(True, previous="a" * 40, current="b" * 40)
    )

    from lib.i18n import tr

    expected = tr("updates.restart_after_build")
    message = window.status_bar.currentMessage()
    assert expected != "updates.restart_after_build"
    assert message == expected
    assert "bbbbbbb" not in message


def test_patch_available_notifies_with_generic_notifications_off(
    window, isolated_store, monkeypatch
):
    """Issue #46: el aviso de parche no puede depender del interruptor genérico.

    Con ``notifications_enabled`` en su valor por defecto (apagado), el único
    aviso era un mensaje de 12 s en la barra de estado y se perdía. El aviso de
    actualización depende de «Avisar de parches y commits nuevos»
    (``patch_check_enabled``), que está activado por defecto.
    """
    isolated_store.set_user("notifications_enabled", False)
    calls = []

    class _Manager:
        def notify(self, *args, **kwargs):
            calls.append((args, kwargs))

    monkeypatch.setattr(
        "lib.notificationSystem.get_notification_manager", lambda: _Manager()
    )
    window._on_patch_checked(
        _status(patch_watch.STATUS_AVAILABLE, remote="f" * 40, message="fix: algo")
    )
    assert calls, (
        "el aviso de parche debe mostrarse aunque las notificaciones genéricas "
        "estén apagadas"
    )


def test_startup_check_skips_the_interval_but_respects_the_setting(
    window, isolated_store, monkeypatch
):
    """Issue #46: abrir la ventana debe consultar aunque no hayan pasado 6 h.

    El intervalo de 6 h se aplica al temporizador, no al arranque; el ajuste
    «Avisar de parches y commits nuevos» se sigue respetando.
    """
    calls = []
    monkeypatch.setattr(patch_watch, "should_check", lambda *a, **k: False)
    monkeypatch.setattr(
        patch_watch,
        "check_for_update",
        lambda **kwargs: calls.append(kwargs) or _status(patch_watch.STATUS_UP_TO_DATE),
    )

    window._patch_thread = None
    window._start_patch_watch(force=True)
    assert window._patch_thread is not None
    window._patch_thread.join(timeout=5)
    assert calls, "el arranque debe comprobar aunque el intervalo no haya vencido"

    isolated_store.set_user("patch_check_enabled", False)
    calls.clear()
    window._patch_thread = None
    window._start_patch_watch(force=True)
    assert window._patch_thread is None
    assert calls == []


def test_repeated_checks_announce_the_same_commit_once(
    window, isolated_store, monkeypatch
):
    """El modo en vivo consulta cada 2 min: el aviso no debe repetirse."""
    calls = []

    class _Manager:
        def notify(self, *args, **kwargs):
            calls.append((args, kwargs))

    monkeypatch.setattr(
        "lib.notificationSystem.get_notification_manager", lambda: _Manager()
    )
    first = _status(patch_watch.STATUS_AVAILABLE, remote="f" * 40, message="fix")
    window._on_patch_checked(first)
    window._on_patch_checked(first)
    assert len(calls) == 1

    window._on_patch_checked(
        _status(patch_watch.STATUS_AVAILABLE, remote="e" * 40, message="otro")
    )
    assert len(calls) == 2


def test_release_channel_uses_release_wording_and_disables_git_update(window):
    """Issue #59: fuera de un clon se avisa de la release, no del commit."""
    i18n.i18n.load_translation("es")
    status = _status(
        patch_watch.STATUS_AVAILABLE,
        remote="v3.3.0",
        release_version="v3.3.0",
        message="Package Maker 3.3.0",
        channel=patch_watch.CHANNEL_RELEASE,
        release_url="https://example.test/release",
    )
    text = window._patch_status_text(status)
    assert "v3.3.0" in text
    assert "commit" not in text.casefold()

    actions = window._update_notification_actions(status)
    assert len(actions) == 1
    assert actions[0].text == i18n.tr("updates.view_release")

    window._patch_status = status
    window._refresh_self_update_button()
    assert window.settings_panel.widgets["conf_patch_update"].isEnabled() is False


def test_git_patch_notification_offers_a_one_click_update(window, monkeypatch):
    """Issue #136: el aviso de un commit nuevo permite actualizar sin buscar el botón."""
    from lib import self_update

    i18n.i18n.load_translation("es")
    monkeypatch.setattr(self_update, "plan", lambda: self_update.Plan(True, ""))
    called = []
    monkeypatch.setattr(
        window, "_on_self_update_requested", lambda: called.append(True)
    )
    status = _status(patch_watch.STATUS_AVAILABLE, remote="f" * 40, message="fix")

    actions = window._update_notification_actions(status)
    assert len(actions) == 1
    assert actions[0].text == i18n.tr("updates.self_update")

    actions[0].callback()
    assert called == [True]


def test_git_patch_notification_has_no_action_when_update_cannot_apply(
    window, monkeypatch
):
    from lib import self_update

    monkeypatch.setattr(
        self_update, "plan", lambda: self_update.Plan(False, "árbol de trabajo sucio")
    )
    status = _status(patch_watch.STATUS_AVAILABLE, remote="f" * 40, message="fix")
    assert window._update_notification_actions(status) == []


def test_patch_notification_includes_the_update_action(window, monkeypatch):
    from lib import self_update

    calls = []

    class _Manager:
        def notify(self, *args, **kwargs):
            calls.append(kwargs)

    monkeypatch.setattr(
        "lib.notificationSystem.get_notification_manager", lambda: _Manager()
    )
    monkeypatch.setattr(self_update, "plan", lambda: self_update.Plan(True, ""))
    window._on_patch_checked(
        _status(patch_watch.STATUS_AVAILABLE, remote="f" * 40, message="fix")
    )

    assert calls, "el aviso de parche debe mostrarse"
    actions = calls[0].get("actions") or []
    assert len(actions) == 1
    assert actions[0].text == i18n.tr("updates.self_update")


def test_the_notice_inspects_the_clone_only_once(window, monkeypatch):
    """El aviso reutiliza el estado del clon para el botón y para la acción.

    ``_on_patch_checked`` consultaba el repositorio dos veces (botón y acción);
    cada consulta son varios procesos git en el hilo de la interfaz.
    """
    from lib import self_update

    plans = []
    monkeypatch.setattr(
        self_update,
        "plan",
        lambda: plans.append(1) or self_update.Plan(True, ""),
    )
    monkeypatch.setattr(window, "_notify_user", lambda *args, **kwargs: True)

    window._on_patch_checked(
        _status(patch_watch.STATUS_AVAILABLE, remote="f" * 40, message="fix")
    )

    assert len(plans) == 1
    assert window.settings_panel.widgets["conf_patch_update"].isEnabled() is True


def test_a_repeated_patch_does_not_reinspect_the_clone(window, monkeypatch):
    """El modo en vivo repite la consulta cada dos minutos sin cambios.

    Sin este corte, cada tick lanzaba los procesos git otra vez en el hilo de
    la interfaz aunque el aviso ya se hubiera publicado.
    """
    from lib import self_update

    plans = []
    monkeypatch.setattr(
        self_update,
        "plan",
        lambda: plans.append(1) or self_update.Plan(True, ""),
    )
    monkeypatch.setattr(window, "_notify_user", lambda *args, **kwargs: True)

    status = _status(patch_watch.STATUS_AVAILABLE, remote="f" * 40, message="fix")
    window._on_patch_checked(status)
    window._on_patch_checked(status)
    assert len(plans) == 1

    window._on_patch_checked(
        _status(patch_watch.STATUS_AVAILABLE, remote="e" * 40, message="otro")
    )
    assert len(plans) == 2, "un commit nuevo sí debe volver a consultar el clon"


def test_button_refresh_reuses_a_supplied_plan(window, monkeypatch):
    from lib import self_update

    plans = []
    monkeypatch.setattr(
        self_update,
        "plan",
        lambda: plans.append(1) or self_update.Plan(False, "sin git"),
    )
    window._patch_status = _status(
        patch_watch.STATUS_AVAILABLE, remote="f" * 40, message="fix"
    )

    window._refresh_self_update_button(self_update.Plan(True, ""))

    assert plans == [], "un plan ya consultado no debe volver a sondear el clon"
    assert window.settings_panel.widgets["conf_patch_update"].isEnabled() is True

    window._refresh_self_update_button(None)
    assert plans == []
    assert window.settings_panel.widgets["conf_patch_update"].isEnabled() is False


def test_release_channel_has_its_own_up_to_date_text(window):
    i18n.i18n.load_translation("es")
    status = _status(
        patch_watch.STATUS_UP_TO_DATE,
        remote="v3.3.0",
        channel=patch_watch.CHANNEL_RELEASE,
    )
    assert window._patch_status_text(status) == i18n.tr("updates.release_up_to_date")
