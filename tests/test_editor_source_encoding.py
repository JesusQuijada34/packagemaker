# -*- coding: utf-8 -*-
"""El editor guarda cada fuente con la codificación que declara.

``EditorWindow`` leía siempre con el decodificador tolerante —que ignora la
cookie PEP 263— y escribía con ``encoding="utf-8"``. Un guion guardado en ANSI
(``# -*- coding: cp1252 -*-``) mostraba el ``€`` como ``U+0080`` y, al guardarlo
sin cambios, pasaba a UTF-8 conservando la cookie: Python lo releía como cp1252
(«Â€») o, con una cookie estricta, el guion dejaba de compilar.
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

CP1252_SOURCE = '# -*- coding: cp1252 -*-\nprecio = "10 €"  # año\n'


def _app():
    """Conserva una referencia viva a la QApplication (Qt aborta si se recolecta)."""
    global _APP
    from PyQt6.QtWidgets import QApplication

    if QApplication.instance() is None:
        _APP = QApplication([])
    return QApplication.instance()


class _Label:
    def __init__(self, text: str = "") -> None:
        self.text = text

    def setText(self, text: str) -> None:
        self.text = text


class _StatusBar:
    def showMessage(self, *_args, **_kwargs) -> None:
        pass


class _Console:
    def __init__(self) -> None:
        self.output = []

    def append_output(self, text: str, **_kwargs) -> None:
        self.output.append(text)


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


def _stub(text: str = "", editor=None):
    class _Stub:
        open_file = pmCodeEditor.EditorWindow.open_file
        _write_file = pmCodeEditor.EditorWindow._write_file
        _retag_editor_cookie = pmCodeEditor.EditorWindow._retag_editor_cookie

    stub = _Stub()
    stub.editor = editor if editor is not None else pmCodeEditor.CodeEditor()
    if text:
        stub.editor.setPlainText(text)
    stub.file_path = None
    stub.source_encoding = None
    stub.status_bar = _StatusBar()
    stub.file_type_label = _Label()
    stub.encoding_label = _Label("UTF-8")
    stub.console_panel = _Console()
    stub._auto_check_deps = False
    stub.update_title = lambda: None
    stub.check_syntax = lambda: None
    return stub


def _open(path):
    stub = _stub()
    stub.open_file(str(path))
    return stub


def _cp1252_file(tmp_path, source=CP1252_SOURCE):
    target = tmp_path / "script.py"
    target.write_bytes(source.encode("cp1252"))
    return target


class TestEditorSourceEncoding:
    def test_cp1252_source_opens_with_its_declared_encoding(self, tmp_path):
        _app()
        target = _cp1252_file(tmp_path)

        stub = _open(target)

        assert "€" in stub.editor.toPlainText()
        assert "\x80" not in stub.editor.toPlainText()
        assert "año" in stub.editor.toPlainText()
        assert stub.source_encoding == "cp1252"
        assert stub.encoding_label.text == "CP1252"
        compile(stub.editor.toPlainText(), "<editor>", "exec")

    def test_saving_an_unchanged_cp1252_source_keeps_its_bytes(self, tmp_path):
        _app()
        target = _cp1252_file(tmp_path)
        original = target.read_bytes()

        stub = _open(target)
        stub._write_file(str(target))

        assert target.read_bytes() == original
        assert stub.encoding_label.text == "CP1252"

    def test_saving_text_that_does_not_fit_the_cookie_rewrites_it(self, tmp_path):
        _app()
        source = "# -*- coding: ascii -*-\nprint('hola')\n"
        target = tmp_path / "script.py"
        target.write_bytes(source.encode("ascii"))

        editor = pmCodeEditor.CodeEditor()
        stub = _stub(editor=editor)
        stub.open_file(str(target))
        assert stub.encoding_label.text == "ASCII"

        editor.setPlainText(source + "precio = '10 €'\n")
        stub._write_file(str(target))

        data = target.read_bytes()
        assert b"coding: utf-8" in data
        # El búfer queda con la cookie que describe los bytes guardados.
        assert editor.toPlainText() == data.decode("utf-8")
        assert stub.encoding_label.text == "UTF-8"

        from lib.blindcubeEngine.source_io import read_python_source

        text, encoding = read_python_source(target)
        assert encoding == "utf-8"
        assert "€" in text
        compile(data.decode("utf-8"), "<editor>", "exec")

    def test_latin1_source_with_an_emoji_switches_to_utf8_and_still_compiles(self, tmp_path):
        _app()
        target = _cp1252_file(tmp_path)

        stub = _open(target)
        stub.editor.setPlainText(stub.editor.toPlainText() + "nota = 'ok 🚀'\n")
        stub._write_file(str(target))

        data = target.read_bytes()
        assert b"coding: utf-8" in data
        compile(data.decode("utf-8"), "<editor>", "exec")

    def test_new_source_with_a_cookie_is_saved_in_that_encoding(self, tmp_path):
        _app()
        target = tmp_path / "nuevo.py"

        stub = _stub(CP1252_SOURCE)
        stub._write_file(str(target))

        assert target.read_bytes() == CP1252_SOURCE.encode("cp1252")
        assert stub.encoding_label.text == "CP1252"

    def test_utf8_bom_source_keeps_its_bom_when_saved(self, tmp_path):
        _app()
        source = 'print("hola")\n'
        target = tmp_path / "script.py"
        target.write_bytes(b"\xef\xbb\xbf" + source.encode("utf-8"))

        stub = _open(target)
        assert stub.source_encoding == "utf-8-sig"
        assert stub.encoding_label.text == "UTF-8-SIG"

        stub._write_file(str(target))
        assert target.read_bytes() == b"\xef\xbb\xbf" + source.encode("utf-8")

    def test_cookie_on_the_second_line_is_honoured(self, tmp_path):
        _app()
        source = "#!/usr/bin/env python\n# -*- coding: latin-1 -*-\nciudad = 'Málaga'\n"
        target = tmp_path / "script.py"
        target.write_bytes(source.encode("latin-1"))

        stub = _open(target)
        # ``tokenize`` normaliza el alias a su nombre canónico.
        assert stub.source_encoding in ("latin-1", "iso-8859-1")
        assert "Málaga" in stub.editor.toPlainText()

        stub._write_file(str(target))
        assert target.read_bytes() == source.encode("latin-1")

    def test_utf16_python_source_falls_back_to_the_tolerant_reader(self, tmp_path):
        _app()
        source = "# -*- coding: utf-8 -*-\nprint('hola')\n"
        target = tmp_path / "script.py"
        target.write_bytes(source.encode("utf-16"))

        stub = _open(target)
        assert stub.editor.toPlainText() == source
        assert stub.source_encoding is None

        stub._write_file(str(target))
        assert target.read_bytes() == source.encode("utf-8")

    def test_text_file_keeps_the_tolerant_reader_and_saves_as_utf8(self, tmp_path):
        _app()
        target = tmp_path / "notas.txt"
        target.write_text("línea uno\n", encoding="utf-16")

        stub = _open(target)
        assert stub.editor.toPlainText() == "línea uno\n"
        assert stub.source_encoding is None
        assert stub.encoding_label.text == "UTF-8"

        stub._write_file(str(target))
        assert target.read_bytes() == "línea uno\n".encode("utf-8")
