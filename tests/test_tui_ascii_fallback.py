# -*- coding: utf-8 -*-
"""La TUI no debe caer en consolas Windows con codificación heredada (R-739d5fec).

``cp1252`` no puede codificar ``✔`` (``\u2714``), así que cada ``print`` con un
glifo decorativo lanzaba ``UnicodeEncodeError`` y abortaba el comando. La TUI
degrada sus símbolos a ASCII cuando la salida no admite UTF-8.
"""
import io
from contextlib import redirect_stdout

import pytest

from lib import tui


def _legacy_stream() -> io.TextIOWrapper:
    """Un stdout que se comporta como la consola cp1252 de Windows."""
    return io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")


def test_ok_does_not_crash_on_cp1252(capsys):
    stream = _legacy_stream()
    with redirect_stdout(stream):
        tui._ok("proyecto creado")
    stream.flush()


def test_err_does_not_crash_on_cp1252():
    stream = _legacy_stream()
    with redirect_stdout(stream):
        tui._err("falló el empaquetado")
    stream.flush()


def test_warn_and_info_do_not_crash_on_cp1252():
    stream = _legacy_stream()
    with redirect_stdout(stream):
        tui._warn("cuidado")
        tui._info("dato")
    stream.flush()


def test_banner_and_rule_do_not_crash_on_cp1252():
    stream = _legacy_stream()
    with redirect_stdout(stream):
        tui._banner()
        tui._hr()
        tui._hr("·")
    stream.flush()


def test_choice_menu_does_not_crash_on_cp1252(monkeypatch):
    stream = _legacy_stream()
    monkeypatch.setattr("builtins.input", lambda *a, **k: "1")
    with redirect_stdout(stream):
        tui._prompt_choice("elige", ["uno", "dos"])
    stream.flush()


@pytest.mark.parametrize("glyph,ascii_form", [
    ("✔", "OK"),
    ("✖", "x"),
    ("⚠", "!"),
    ("ℹ", "i"),
    ("›", ">"),
    ("●", "*"),
    ("○", "-"),
    ("─", "-"),
    ("█", "#"),
    ("·", "."),
])
def test_glyphs_degrade_to_ascii(glyph, ascii_form, monkeypatch):
    monkeypatch.setattr(tui, "_ASCII_ONLY", True)
    assert tui._sym(glyph) == ascii_form


def test_glyphs_pass_through_when_utf8(monkeypatch):
    monkeypatch.setattr(tui, "_ASCII_ONLY", False)
    assert tui._sym("✔") == "✔"


def test_ascii_detection_reads_the_stream_encoding(monkeypatch):
    monkeypatch.setattr(tui.sys, "stdout", _legacy_stream())
    assert tui._stdout_is_ascii() is True

    utf8 = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    monkeypatch.setattr(tui.sys, "stdout", utf8)
    assert tui._stdout_is_ascii() is False


def test_ascii_detection_survives_a_stream_without_encoding(monkeypatch):
    class NoEncoding:
        def write(self, _):
            return 0

    monkeypatch.setattr(tui.sys, "stdout", NoEncoding())
    assert tui._stdout_is_ascii() is False
