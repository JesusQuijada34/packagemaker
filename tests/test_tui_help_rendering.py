# -*- coding: utf-8 -*-
"""La ayuda de la TUI no debe caerse con una línea en blanco con espacios.

R-9b4e1c72: ``_screen_help`` comprobaba ``_line.startswith("  ")`` y luego
indexaba ``_line.strip()[0]``. Una línea formada sólo por espacios pasaba el
filtro de línea vacía y el índice reventaba con ``IndexError``, cerrando la
TUI. Basta con que un catálogo deje una línea con sangría al traducir.
"""

import io

from lib import tui


def _render_help(monkeypatch, body: str) -> str:
    monkeypatch.setattr(tui, "_clear", lambda *a, **k: None)
    monkeypatch.setattr(tui, "_banner", lambda *a, **k: None)
    monkeypatch.setattr(tui, "_pause", lambda *a, **k: None)
    monkeypatch.setattr(tui, "bold", lambda text: f"<b>{text}</b>")
    monkeypatch.setattr(tui, "dim", lambda text: f"<d>{text}</d>")
    monkeypatch.setattr(tui, "cyan", lambda text: text)
    monkeypatch.setattr(tui, "white", lambda text: text)

    def fake_tr(key, *args, **kwargs):
        if key == "tui.help_body":
            return body
        if key == "tui.help_intro":
            return "Intro"
        return key

    monkeypatch.setattr(tui, "tr", fake_tr)
    output = io.StringIO()
    monkeypatch.setattr("sys.stdout", output)
    tui._screen_help()
    return output.getvalue()


def test_whitespace_only_line_does_not_crash(monkeypatch):
    rendered = _render_help(monkeypatch, "  \n  1. Uno")
    assert "\n\n" in rendered
    assert "<b>  1. Uno</b>" in rendered


def test_indented_number_is_bold_and_plain_text_is_untouched(monkeypatch):
    rendered = _render_help(monkeypatch, "  2. Dos\n\t3. Tres\ntexto")
    assert "<b>  2. Dos</b>" in rendered
    assert "\t3. Tres" in rendered
    assert "texto" in rendered
    assert "<b>\t3. Tres</b>" not in rendered


def test_empty_body_renders_without_crashing(monkeypatch):
    rendered = _render_help(monkeypatch, "")
    assert rendered.strip()


def test_body_with_only_whitespace_renders_blank_lines(monkeypatch):
    rendered = _render_help(monkeypatch, "   \n\t\n  ")
    assert rendered.count("\n") >= 3


def test_crlf_blank_line_does_not_crash(monkeypatch):
    rendered = _render_help(monkeypatch, "  \r\n  1. Uno\r\n")
    assert "<b>  1. Uno" in rendered
