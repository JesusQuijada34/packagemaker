# -*- coding: utf-8 -*-
"""Los ajustes del editor no deben borrar los proyectos recientes (R-9d3f5a18).

``data/pmCodeEditor/editor_config.json`` lo comparten el panel y el editor.
Guardar el intérprete desde el editor escribía sólo sus cuatro claves y
eliminaba ``recent_projects``; además truncaba el destino antes de escribir.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pmCodeEditor = pytest.importorskip("pmCodeEditor")

SETTINGS = {
    "exclude_pyqt": False,
    "exclude_local": True,
    "auto_check": True,
    "default_interpreter": "/usr/bin/python3",
}


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class TestSaveEditorSettings:
    def test_keeps_keys_owned_by_the_dashboard(self, tmp_path):
        path = tmp_path / "editor_config.json"
        path.write_text(
            json.dumps({"recent_projects": ["/a", "/b"], "window": {"width": 900}}),
            encoding="utf-8",
        )

        assert pmCodeEditor.save_editor_settings(path, SETTINGS) is True

        saved = _read(path)
        assert saved["recent_projects"] == ["/a", "/b"]
        assert saved["window"] == {"width": 900}
        assert saved["exclude_pyqt"] is False
        assert saved["default_interpreter"] == "/usr/bin/python3"

    def test_creates_the_file_when_missing(self, tmp_path):
        path = tmp_path / "nested" / "editor_config.json"

        assert pmCodeEditor.save_editor_settings(path, SETTINGS) is True

        assert _read(path) == SETTINGS

    def test_corrupt_document_is_replaced(self, tmp_path):
        path = tmp_path / "editor_config.json"
        path.write_text("{no es json", encoding="utf-8")

        assert pmCodeEditor.save_editor_settings(path, SETTINGS) is True

        assert _read(path) == SETTINGS

    def test_non_object_document_is_replaced(self, tmp_path):
        path = tmp_path / "editor_config.json"
        path.write_text(json.dumps(["no", "es", "objeto"]), encoding="utf-8")

        assert pmCodeEditor.save_editor_settings(path, SETTINGS) is True

        assert _read(path) == SETTINGS

    def test_write_failure_keeps_the_previous_document(self, tmp_path, monkeypatch):
        path = tmp_path / "editor_config.json"
        original = json.dumps({"recent_projects": ["/a"]})
        path.write_text(original, encoding="utf-8")

        def _boom(*_args, **_kwargs):
            raise OSError("disco lleno")

        monkeypatch.setattr(pmCodeEditor, "write_json_atomic", _boom)

        assert pmCodeEditor.save_editor_settings(path, SETTINGS) is False
        assert path.read_text(encoding="utf-8") == original
        assert [p.name for p in tmp_path.iterdir()] == ["editor_config.json"]

    def test_success_leaves_no_temporary_files(self, tmp_path):
        path = tmp_path / "editor_config.json"

        assert pmCodeEditor.save_editor_settings(path, SETTINGS) is True

        assert [p.name for p in tmp_path.iterdir()] == ["editor_config.json"]


class TestEditorWindowWiring:
    def test_save_editor_config_uses_the_merge_helper(self, tmp_path, monkeypatch):
        path = tmp_path / "editor_config.json"
        path.write_text(json.dumps({"recent_projects": ["/a"]}), encoding="utf-8")
        monkeypatch.setattr(pmCodeEditor, "EDITOR_CONFIG_PATH", path)

        class _Stub:
            _save_editor_config = pmCodeEditor.EditorWindow._save_editor_config

        assert _Stub()._save_editor_config(SETTINGS) is True

        saved = _read(path)
        assert saved["recent_projects"] == ["/a"]
        assert saved["auto_check"] is True
