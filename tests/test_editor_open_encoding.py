# -*- coding: utf-8 -*-
"""El editor de código abre los archivos del usuario con su codificación real.

``EditorWindow.open_file`` leía siempre con ``open(..., encoding="utf-8")``. Un
guion ``.py`` guardado como «UTF-8 con BOM» —lo normal en Windows— se cargaba con
el carácter ``\\ufeff`` al principio, así que ``check_syntax`` marcaba un error de
sintaxis en la línea 1 aunque el archivo fuera Python válido. Un archivo en
«Unicode» (UTF-16) ni siquiera abría: ``UnicodeDecodeError`` mostraba el diálogo
«No se pudo abrir». El diálogo de diferencias sufría lo mismo al leer el original.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pmCodeEditor = pytest.importorskip("pmCodeEditor")
pytest.importorskip("PyQt6.QtWidgets")

_APP = None


def _app():
    """Conserva una referencia viva a la QApplication (Qt aborta si se recolecta)."""
    global _APP
    from PyQt6.QtWidgets import QApplication

    if QApplication.instance() is None:
        _APP = QApplication([])
    return QApplication.instance()


class _Editor:
    def __init__(self) -> None:
        self.text = None

    def setPlainText(self, text: str) -> None:
        self.text = text


class _StatusBar:
    def showMessage(self, *_args, **_kwargs) -> None:
        pass


class _Label:
    def __init__(self) -> None:
        self.text = None

    def setText(self, text: str) -> None:
        self.text = text

    def setHtml(self, text: str) -> None:
        self.text = text


@pytest.fixture(autouse=True)
def _no_modal_dialog(monkeypatch):
    """Evita que un ``QMessageBox.critical`` modal bloquee la suite."""
    calls = []

    class _FakeBox:
        @staticmethod
        def critical(*args, **kwargs):
            calls.append(args)

    monkeypatch.setattr(pmCodeEditor, "QMessageBox", _FakeBox)
    return calls


def _open_stub(syntax_calls, opened_calls):
    class _Stub:
        open_file = pmCodeEditor.EditorWindow.open_file

    stub = _Stub()
    stub.editor = _Editor()
    stub.file_path = None
    stub.source_encoding = None
    stub.status_bar = _StatusBar()
    stub.file_type_label = _Label()
    stub.encoding_label = _Label()
    stub._auto_check_deps = False
    stub.check_dependencies = lambda: opened_calls.append("deps")
    stub.update_title = lambda: None
    stub.check_syntax = lambda: syntax_calls.append(stub.editor.text)
    return stub


class TestEditorOpenFileEncoding:
    def test_utf8_bom_python_file_opens_without_a_false_syntax_error(self, tmp_path):
        _app()
        source = 'print("hola")\n'
        target = tmp_path / "script.py"
        target.write_bytes(b"\xef\xbb\xbf" + source.encode("utf-8"))

        syntax_calls, _ = [], []
        stub = _open_stub(syntax_calls, _)
        stub.open_file(str(target))

        assert stub.editor.text is not None
        assert not stub.editor.text.startswith("\ufeff")
        # El texto cargado es Python válido: ``compile`` no debe fallar.
        compile(stub.editor.text, "<editor>", "exec")
        assert syntax_calls == [source]

    def test_utf16_text_file_opens_with_its_real_content(self, tmp_path):
        _app()
        target = tmp_path / "notas.txt"
        target.write_text("línea uno\nlínea dos\n", encoding="utf-16")

        syntax_calls, _ = [], []
        stub = _open_stub(syntax_calls, _)
        stub.open_file(str(target))

        assert stub.editor.text == "línea uno\nlínea dos\n"

    def test_diff_against_a_utf16_original_does_not_error(self, tmp_path):
        _app()
        original = tmp_path / "viejo.txt"
        original.write_text("uno\ndos\n", encoding="utf-16")

        class _DiffStub:
            compare_with_content = pmCodeEditor.DiffDialog.compare_with_content
            _escape_html = pmCodeEditor.DiffDialog._escape_html

        stub = _DiffStub()
        stub.file1_path = None
        stub.file2_path = None
        stub.file1_btn = _Label()
        stub.file2_btn = _Label()
        stub.diff_display = _Label()
        stub.info_label = _Label()
        stub._check_ready = lambda: None

        stub.compare_with_content(str(original), "uno\ntres\n")

        assert stub.diff_display.text is not None
        assert "tres" in stub.diff_display.text

    def test_crlf_file_opens_with_normalized_newlines(self, tmp_path):
        _app()
        target = tmp_path / "script.py"
        target.write_bytes(b'print("uno")\r\nprint("dos")\r\n')

        syntax_calls, _ = [], []
        stub = _open_stub(syntax_calls, _)
        stub.open_file(str(target))

        assert "\r" not in stub.editor.text
        assert stub.editor.text == 'print("uno")\nprint("dos")\n'
        compile(stub.editor.text, "<editor>", "exec")

    def test_diff_does_not_flag_unchanged_lines_over_line_endings(self, tmp_path):
        _app()
        original = tmp_path / "viejo.txt"
        original.write_bytes(b"uno\r\ndos\r\n")

        class _DiffStub:
            compare_with_content = pmCodeEditor.DiffDialog.compare_with_content
            _escape_html = pmCodeEditor.DiffDialog._escape_html

        stub = _DiffStub()
        stub.file1_path = None
        stub.file2_path = None
        stub.file1_btn = _Label()
        stub.file2_btn = _Label()
        stub.diff_display = _Label()
        stub.info_label = _Label()
        stub._check_ready = lambda: None

        stub.compare_with_content(str(original), "uno\ntres\n")

        html = stub.diff_display.text
        assert html is not None
        # «uno» no cambió: no debe aparecer ni como eliminada ni como añadida.
        assert "-uno" not in html
        assert "+uno" not in html
        assert "-dos" in html
        assert "+tres" in html
