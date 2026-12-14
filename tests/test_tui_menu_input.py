# -*- coding: utf-8 -*-
"""La TUI no debe cerrarse cuando el usuario pulsa Enter o escribe una letra.

``_select_menu`` devolvía -1 tanto para «volver» como para una entrada no
numérica, y ``run_tui`` interpreta -1 como salir. Pulsar Enter en el menú
principal, o teclear cualquier texto que no fuera un número, cerraba la
aplicación en vez de repintar el menú.
"""

import io

import pytest

from lib import i18n as i18n_module
from lib import tui


class _Store:
    def __init__(self, language="es"):
        self.values = {"base_dir": "/tmp/projects", "language": language}

    def get_user(self, key, default=None):
        return self.values.get(key, default)

    def set_user(self, key, value):
        self.values[key] = value

    def save(self):
        return True


def _feed(monkeypatch, values):
    sequence = iter(values)
    monkeypatch.setattr("builtins.input", lambda *args, **kwargs: next(sequence))


@pytest.mark.parametrize("value", ["", "abc", "1 2", "-", "q?"])
def test_invalid_menu_input_is_not_back(monkeypatch, value):
    _feed(monkeypatch, [value])

    assert tui._select_menu("opción") == -2


@pytest.mark.parametrize("value", ["q", "b", "quit", "back"])
def test_explicit_back_still_returns_minus_one(monkeypatch, value):
    _feed(monkeypatch, [value])

    assert tui._select_menu("opción") == -1


def test_numeric_choice_is_returned(monkeypatch):
    _feed(monkeypatch, ["3"])

    assert tui._select_menu("opción") == 3


def test_eof_still_exits(monkeypatch):
    def _eof(*args, **kwargs):
        raise EOFError

    monkeypatch.setattr("builtins.input", _eof)

    assert tui._select_menu("opción") == -1


def test_main_menu_repaints_on_enter_and_exits_on_zero(monkeypatch):
    previous = i18n_module.i18n.get_current_lang()
    monkeypatch.setattr("lib.pm_data.get_pm_data", lambda: _Store())
    for name in ("_clear", "_banner"):
        monkeypatch.setattr(tui, name, lambda *a, **k: None)

    answers = iter(["", "0"])
    calls = []

    def _input(prompt=""):
        calls.append(prompt)
        return next(answers)

    monkeypatch.setattr("builtins.input", _input)

    output = io.StringIO()
    try:
        with pytest.raises(SystemExit) as exit_info:
            with monkeypatch.context() as patch:
                patch.setattr("sys.stdout", output)
                tui.run_tui()
    finally:
        i18n_module.i18n.initialize_headless(previous)

    assert exit_info.value.code == 0
    assert len(calls) == 2, "pulsar Enter debe repintar el menú, no salir"
    assert "Hasta pronto" in output.getvalue()
