# -*- coding: utf-8 -*-
"""El editor guarda los archivos del usuario de forma atómica (R-5c8d1e74).

``EditorWindow._write_file`` abría el destino con ``open(..., 'w')`` y escribía
el texto directamente. Ese ``open`` trunca el archivo antes de la primera
escritura: un fallo a mitad (disco lleno, cierre forzado, destino bloqueado por
otro proceso) dejaba el archivo del usuario vacío o incompleto y se perdía el
contenido anterior. Ahora pasa por ``file_ops.write_text_atomic``, que escribe
un temporal en la misma carpeta y lo sustituye de forma atómica.
"""

from __future__ import annotations

import os
import stat
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pmCodeEditor = pytest.importorskip("pmCodeEditor")

from lib import file_ops  # noqa: E402


class _Text:
    def __init__(self, text: str) -> None:
        self._text = text

    def toPlainText(self) -> str:
        return self._text


class _StatusBar:
    def __init__(self) -> None:
        self.messages = []

    def showMessage(self, message: str, timeout: int = 0) -> None:
        self.messages.append(message)


class _Console:
    def __init__(self) -> None:
        self.lines = []

    def append_output(self, line: str) -> None:
        self.lines.append(line)


class _Label:
    def __init__(self) -> None:
        self.text = ""

    def setText(self, text: str) -> None:
        self.text = text


def _editor(text: str):
    class _Stub:
        _write_file = pmCodeEditor.EditorWindow._write_file

    stub = _Stub()
    stub.editor = _Text(text)
    stub.source_encoding = None
    stub.status_bar = _StatusBar()
    stub.console_panel = _Console()
    stub.encoding_label = _Label()
    return stub


def _leftovers(directory: Path, expected: str) -> list:
    return sorted(p.name for p in directory.iterdir() if p.name != expected)


def _fail_replace(monkeypatch):
    def _boom(*_args, **_kwargs):
        raise OSError("destino bloqueado")

    monkeypatch.setattr(file_ops, "replace_file", _boom)


class TestWriteTextAtomic:
    def test_round_trip_leaves_no_temp(self, tmp_path):
        target = tmp_path / "script.py"

        file_ops.write_text_atomic(target, "print('hola')\n")

        assert target.read_text(encoding="utf-8") == "print('hola')\n"
        assert _leftovers(tmp_path, "script.py") == []

    def test_replace_failure_keeps_the_previous_file(self, tmp_path, monkeypatch):
        target = tmp_path / "script.py"
        target.write_text("anterior\n", encoding="utf-8")
        _fail_replace(monkeypatch)

        with pytest.raises(OSError):
            file_ops.write_text_atomic(target, "nuevo\n")

        assert target.read_text(encoding="utf-8") == "anterior\n"
        assert _leftovers(tmp_path, "script.py") == []


class TestAtomicWritePermissions:
    """El reemplazo atómico no debe cambiar los permisos del archivo.

    ``mkstemp`` crea el temporal con ``0600``, así que al sustituir el destino
    un script perdía el permiso de ejecución y los archivos nuevos quedaban
    sólo legibles por su dueño.
    """

    @pytest.mark.skipif(os.name == "nt", reason="POSIX file modes")
    def test_text_save_preserves_the_executable_bit(self, tmp_path):
        target = tmp_path / "run.sh"
        target.write_text("#!/bin/sh\n", encoding="utf-8")
        os.chmod(target, 0o755)

        file_ops.write_text_atomic(target, "#!/bin/sh\necho hola\n")

        assert stat.S_IMODE(target.stat().st_mode) == 0o755
        assert target.read_text(encoding="utf-8") == "#!/bin/sh\necho hola\n"

    @pytest.mark.skipif(os.name == "nt", reason="POSIX file modes")
    def test_bytes_save_preserves_a_restricted_mode(self, tmp_path):
        target = tmp_path / "token.bin"
        target.write_bytes(b"old")
        os.chmod(target, 0o640)

        file_ops.write_bytes_atomic(target, b"new")

        assert stat.S_IMODE(target.stat().st_mode) == 0o640

    @pytest.mark.skipif(os.name == "nt", reason="POSIX file modes")
    def test_json_save_preserves_the_mode(self, tmp_path):
        target = tmp_path / "state.json"
        target.write_text("{}", encoding="utf-8")
        os.chmod(target, 0o600)

        file_ops.write_json_atomic(target, {"a": 1})

        assert stat.S_IMODE(target.stat().st_mode) == 0o600

    @pytest.mark.skipif(os.name == "nt", reason="POSIX file modes")
    def test_new_file_respects_the_umask_when_asked(self, tmp_path):
        target = tmp_path / "nuevo.py"
        previous = os.umask(0o022)
        try:
            file_ops.write_text_atomic(target, "print(1)\n", mode=0o666)
        finally:
            os.umask(previous)

        assert stat.S_IMODE(target.stat().st_mode) == 0o644

    @pytest.mark.skipif(os.name == "nt", reason="POSIX file modes")
    def test_new_file_defaults_to_owner_only(self, tmp_path):
        target = tmp_path / "secreto.json"

        file_ops.write_json_atomic(target, {"token": "x"})

        assert stat.S_IMODE(target.stat().st_mode) == 0o600


class TestEditorSave:
    def test_saves_the_editor_text(self, tmp_path):
        target = tmp_path / "app.py"
        editor = _editor("print('hola')\n")

        editor._write_file(str(target))

        assert target.read_text(encoding="utf-8") == "print('hola')\n"
        assert _leftovers(tmp_path, "app.py") == []
        assert editor.status_bar.messages
        assert editor.console_panel.lines

    @pytest.mark.skipif(os.name == "nt", reason="POSIX file modes")
    def test_new_editor_file_respects_the_umask(self, tmp_path):
        target = tmp_path / "nuevo.py"
        previous = os.umask(0o022)
        try:
            _editor("print('nuevo')\n")._write_file(str(target))
        finally:
            os.umask(previous)

        assert stat.S_IMODE(target.stat().st_mode) == 0o644

    def test_failed_save_keeps_the_previous_content(self, tmp_path, monkeypatch):
        target = tmp_path / "app.py"
        target.write_text("print('anterior')\n", encoding="utf-8")
        errors = []
        monkeypatch.setattr(
            pmCodeEditor.QMessageBox,
            "critical",
            lambda *args, **kwargs: errors.append(args),
        )
        _fail_replace(monkeypatch)

        _editor("print('nuevo')\n")._write_file(str(target))

        assert target.read_text(encoding="utf-8") == "print('anterior')\n"
        assert _leftovers(tmp_path, "app.py") == []
        assert errors

    def test_failed_save_of_a_new_file_leaves_nothing(self, tmp_path, monkeypatch):
        target = tmp_path / "nuevo.py"
        monkeypatch.setattr(
            pmCodeEditor.QMessageBox, "critical", lambda *args, **kwargs: None
        )
        _fail_replace(monkeypatch)

        _editor("print('nuevo')\n")._write_file(str(target))

        assert not target.exists()
        assert _leftovers(tmp_path, "nuevo.py") == []
