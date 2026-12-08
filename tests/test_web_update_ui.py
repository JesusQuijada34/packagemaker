# -*- coding: utf-8 -*-
"""Vía web de Q-041 en la tarjeta Actualizaciones y en los catálogos.

El motor se prueba en ``test_self_update_web.py``; aquí se comprueba que la
ventana ofrece el botón, que sólo se enciende cuando el plan lo permite, que el
trabajador llama a ``apply_from_web`` y que las catorce traducciones existen.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication, QPushButton  # noqa: E402

import lib.i18n as i18n  # noqa: E402
from lib import patch_watch, pm_data, self_update  # noqa: E402

_APP = None
LANGS = ("es", "en", "fr", "de", "it", "pt", "nl", "pl", "tr", "ru", "ja", "ko", "zh", "ar")
KEYS = ("web_update", "web_update_confirm", "web_update_error")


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
    monkeypatch.delenv(patch_watch.DISABLE_ENV, raising=False)
    monkeypatch.delenv(self_update.DISABLE_ENV, raising=False)
    monkeypatch.setattr(patch_watch, "should_check", lambda *a, **k: False)
    monkeypatch.setattr(patch_watch, "should_check_seconds", lambda *a, **k: False)
    monkeypatch.setattr(
        patch_watch,
        "check_for_update",
        lambda **kwargs: patch_watch.PatchStatus(patch_watch.STATUS_UP_TO_DATE),
    )
    import packagemaker as pm

    isolated_store.set_user("patch_check_enabled", False)
    win = pm.PackageTodoGUI()
    isolated_store.set_user("patch_check_enabled", True)
    win.page_config
    yield win
    win.close()
    qt_app.processEvents()


def _patch(remote="b" * 40):
    return patch_watch.PatchStatus(
        patch_watch.STATUS_AVAILABLE, local="a" * 40, remote=remote
    )


def test_the_card_offers_the_web_button(window):
    button = window.settings_panel.widgets["conf_patch_update_web"]
    assert isinstance(button, QPushButton)
    assert button.text()
    assert button.isEnabled() is False


def test_the_web_button_toggles_with_its_setter(window):
    button = window.settings_panel.widgets["conf_patch_update_web"]
    window.settings_panel.set_web_update_available(True)
    assert button.isEnabled() is True
    window.settings_panel.set_web_update_available(False)
    assert button.isEnabled() is False


def test_the_web_button_emits_its_signal(window):
    received = []
    window.settings_panel.webUpdateRequested.connect(lambda: received.append(1))
    window.settings_panel.set_web_update_available(True)
    window.settings_panel.widgets["conf_patch_update_web"].click()
    assert received == [1]


def test_refresh_enables_the_web_path_for_a_copy_without_git(window, monkeypatch):
    monkeypatch.setattr(
        self_update, "plan", lambda *a, **k: self_update.Plan(False, self_update.REASON_DIRTY)
    )
    monkeypatch.setattr(
        self_update, "web_plan", lambda *a, **k: self_update.Plan(True, self_update.REASON_OK)
    )

    window._on_patch_checked(_patch())

    widgets = window.settings_panel.widgets
    assert widgets["conf_patch_update"].isEnabled() is False
    assert widgets["conf_patch_update_web"].isEnabled() is True


def test_refresh_keeps_the_web_path_off_in_metered_mode(window, monkeypatch):
    monkeypatch.setattr(
        self_update,
        "web_plan",
        lambda *a, **k: self_update.Plan(False, self_update.REASON_METERED),
    )

    window._on_patch_checked(_patch())

    assert window.settings_panel.widgets["conf_patch_update_web"].isEnabled() is False


def test_the_web_worker_applies_the_remote_commit(window, monkeypatch):
    calls = {}

    def fake_apply(sha, *args, **kwargs):
        calls["sha"] = sha
        return self_update.Result(True, current=sha, changes=(object(),))

    monkeypatch.setattr(self_update, "apply_from_web", fake_apply)
    received = []
    window.selfUpdateFinished.connect(received.append)

    window._web_update_worker("c" * 40)

    assert calls["sha"] == "c" * 40
    assert received and received[0].ok is True


def test_a_blocked_plan_does_not_start_the_download(window, monkeypatch):
    monkeypatch.setattr(
        self_update,
        "web_plan",
        lambda *a, **k: self_update.Plan(False, self_update.REASON_METERED),
    )
    calls = []
    monkeypatch.setattr(self_update, "apply_from_web", lambda *a, **k: calls.append(1))
    window._on_patch_checked(_patch())

    window._on_web_update_requested()

    assert calls == []


def test_every_catalog_translates_the_web_keys():
    english = json.loads((ROOT / "lang" / "en.json").read_text(encoding="utf-8"))["updates"]
    for code in LANGS:
        catalog = json.loads(
            (ROOT / "lang" / f"{code}.json").read_text(encoding="utf-8")
        )["updates"]
        for key in KEYS:
            assert catalog.get(key), f"{code} carece de updates.{key}"
            if code not in ("es", "en"):
                assert catalog[key] != english[key], f"{code}:{key} sigue en inglés"
