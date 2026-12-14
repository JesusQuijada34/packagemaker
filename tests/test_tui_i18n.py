# -*- coding: utf-8 -*-
"""El TUI debe arrancar en el idioma configurado y traducir su menú.

R-8c3d5f21: ``run_tui`` no inicializaba ``i18n`` (sólo lo hacía la GUI), así
que la consola arrancaba siempre en español y el idioma guardado en
Configuración no se aplicaba ni al abrir ni al guardar. Además, las siete
etiquetas de ``_MAIN_MENU`` no existían en ningún catálogo y se mostraban como
``tui.menu_create`` y compañía.
"""

import io
import json
from pathlib import Path

import pytest

from lib import i18n as i18n_module
from lib import tui

ROOT = Path(__file__).resolve().parents[1]
LANGS = (
    "es",
    "en",
    "fr",
    "de",
    "it",
    "pt",
    "nl",
    "pl",
    "tr",
    "ru",
    "ja",
    "ko",
    "zh",
    "ar",
)
MENU_KEYS = [key for key, _screen in tui._MAIN_MENU]


class _Store:
    def __init__(self, language: str):
        self.values = {"base_dir": "/tmp/projects", "language": language}
        self.saved = []
        self.reset = False

    def get_user(self, key, default=None):
        return self.values.get(key, default)

    def set_user(self, key, value):
        self.saved.append((key, value))
        self.values[key] = value

    def save(self):
        return True

    def reset_user_configuration(self):
        return self.reset


def test_every_main_menu_label_exists_in_every_catalog():
    for code in LANGS:
        catalog = json.loads(
            (ROOT / "lang" / f"{code}.json").read_text(encoding="utf-8")
        )
        labels = catalog.get("tui", {})
        for key in MENU_KEYS:
            name = key.split(".", 1)[1]
            assert name in labels, f"{code}: falta {key}"
            assert labels[name] and labels[name] != key


def test_run_tui_applies_the_configured_language(monkeypatch):
    previous = i18n_module.i18n.get_current_lang()
    store = _Store("en")
    monkeypatch.setattr("lib.pm_data.get_pm_data", lambda: store)
    monkeypatch.setattr("builtins.input", lambda *args, **kwargs: "q")
    for name in ("_clear", "_banner"):
        monkeypatch.setattr(tui, name, lambda *a, **k: None)

    output = io.StringIO()
    try:
        with pytest.raises(SystemExit):
            with monkeypatch.context() as patch:
                patch.setattr("sys.stdout", output)
                tui.run_tui()
    finally:
        i18n_module.i18n.initialize_headless(previous)

    text = output.getvalue()
    assert "Create project" in text
    assert "tui.menu_create" not in text


def _run_config(monkeypatch, language, *, action=0, chosen_idx=0, reset=False):
    store = _Store(language)
    store.reset = reset
    applied = []
    monkeypatch.setattr("lib.pm_data.get_pm_data", lambda: store)
    monkeypatch.setattr("lib.tui._apply_language", applied.append)
    monkeypatch.setattr(
        "lib.i18n.get_available_languages",
        lambda: [("es", "Español"), ("en", "English"), ("fr", "Français")],
    )
    monkeypatch.setattr(tui, "_clear", lambda *a, **k: None)
    monkeypatch.setattr(tui, "_banner", lambda *a, **k: None)
    for name in ("_info", "_ok", "_err", "_warn", "_pause"):
        monkeypatch.setattr(tui, name, lambda *a, **k: None)
    monkeypatch.setattr(
        tui, "_prompt", lambda label, default="": default
    )
    choices = iter([action, chosen_idx])
    monkeypatch.setattr(
        tui, "_prompt_choice", lambda label, options, default=0: next(choices)
    )
    monkeypatch.setattr(
        tui, "_prompt_bool", lambda label, default=True: True
    )
    tui._screen_config()
    return store, applied


def test_saving_config_applies_the_new_language(monkeypatch):
    store, applied = _run_config(monkeypatch, "en", chosen_idx=2)

    assert ("language", "fr") in store.saved
    assert applied == ["fr"]


def test_reset_config_reloads_the_default_language(monkeypatch):
    monkeypatch.setattr(tui, "_configured_language", lambda: "es")
    _store, applied = _run_config(monkeypatch, "en", action=1, reset=True)

    assert applied == ["es"]


def test_apply_language_falls_back_to_spanish(monkeypatch):
    def broken(_code):
        raise OSError("catálogo ilegible")

    monkeypatch.setattr(i18n_module.i18n, "initialize_headless", broken)

    assert tui._apply_language("fr") == "es"
