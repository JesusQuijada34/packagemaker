# -*- coding: utf-8 -*-
"""Los ajustes locales del IDE sobreviven a un archivo con BOM o en UTF-16.

``data/pmCodeEditor/editor_config.json`` lo comparten el dashboard y el editor,
y ``data/pmCodeEditor/config.json`` guarda los Python portables. Se leían
siempre como UTF-8: un archivo guardado como «UTF-8 con BOM» o «Unicode»
(UTF-16) hacía que el dashboard y el gestor de Python portable abortaran con
``UnicodeDecodeError`` (que no es ``OSError``) y que guardar los ajustes del
editor lanzara el mismo error. Con BOM la lectura no reventaba, pero el
contenido se descartaba y el siguiente guardado lo sobrescribía con los valores
por defecto, perdiendo los proyectos recientes y el intérprete elegido.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

_APP = None


def _app():
    global _APP
    from PyQt6.QtWidgets import QApplication

    if QApplication.instance() is None:
        _APP = QApplication([])
    return QApplication.instance()


def _write(path: Path, payload: dict, encoding: str) -> None:
    text = json.dumps(payload)
    if encoding == "utf-16":
        path.write_text(text, encoding="utf-16")
    elif encoding == "utf-8-sig":
        path.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))
    else:
        raise AssertionError(encoding)


ENCODINGS = ["utf-16", "utf-8-sig"]
PAYLOAD = {"recent_projects": ["/uno", "/dos"], "default_interpreter": "/usr/bin/python3"}


class TestDashboardEditorConfig:
    @pytest.fixture()
    def dashboard(self, monkeypatch):
        _app()
        import lib.pm_dashboard as dashboard_module

        return dashboard_module

    @pytest.mark.parametrize("encoding", ENCODINGS)
    def test_dashboard_loads_the_saved_config(self, dashboard, tmp_path, monkeypatch, encoding):
        path = tmp_path / "editor_config.json"
        _write(path, PAYLOAD, encoding)
        monkeypatch.setattr(dashboard, "EDITOR_CONFIG_PATH", path)

        window = dashboard.DashboardWindow()
        try:
            assert window.config["recent_projects"] == ["/uno", "/dos"]
            assert window.python_path == "/usr/bin/python3"
        finally:
            window.deleteLater()

    @pytest.mark.parametrize("encoding", ENCODINGS)
    def test_dashboard_rewrites_the_store_as_plain_utf8(self, dashboard, tmp_path, monkeypatch, encoding):
        path = tmp_path / "editor_config.json"
        _write(path, PAYLOAD, encoding)
        monkeypatch.setattr(dashboard, "EDITOR_CONFIG_PATH", path)

        window = dashboard.DashboardWindow()
        try:
            assert window.save_config() is True
        finally:
            window.deleteLater()

        raw = path.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf")
        assert json.loads(raw.decode("utf-8"))["recent_projects"] == ["/uno", "/dos"]


class TestEditorSettingsMerge:
    @pytest.mark.parametrize("encoding", ENCODINGS)
    def test_merge_keeps_the_dashboard_keys(self, tmp_path, encoding):
        pmCodeEditor = pytest.importorskip("pmCodeEditor")
        path = tmp_path / "editor_config.json"
        _write(path, {"recent_projects": ["/a", "/b"], "window": {"width": 900}}, encoding)

        assert pmCodeEditor.save_editor_settings(path, {"auto_check": False}) is True

        saved = json.loads(path.read_bytes().decode("utf-8"))
        assert saved["recent_projects"] == ["/a", "/b"]
        assert saved["window"] == {"width": 900}
        assert saved["auto_check"] is False

    @pytest.mark.parametrize("encoding", ENCODINGS)
    def test_editor_window_loads_the_shared_config(self, tmp_path, monkeypatch, encoding):
        pmCodeEditor = pytest.importorskip("pmCodeEditor")
        path = tmp_path / "editor_config.json"
        _write(
            path,
            {
                "auto_check": False,
                "exclude_pyqt": False,
                "exclude_local": False,
                "default_interpreter": sys.executable,
            },
            encoding,
        )
        monkeypatch.setattr(pmCodeEditor, "EDITOR_CONFIG_PATH", path)

        class _DependencyStub:
            exclude_pyqt = True
            exclude_local = True

        dependency = _DependencyStub()
        monkeypatch.setattr(pmCodeEditor, "get_dependency_manager", lambda _parent: dependency)

        class _WindowStub:
            _auto_check_deps = True
            python_path = ""

        stub = _WindowStub()
        pmCodeEditor.EditorWindow._load_editor_config(stub)

        assert stub._auto_check_deps is False
        assert stub.python_path == sys.executable
        assert dependency.exclude_pyqt is False


class TestPortablePythonConfig:
    @pytest.mark.parametrize("encoding", ENCODINGS)
    def test_portable_manager_keeps_its_installations(self, tmp_path, encoding):
        from lib.python_portable_manager import PythonPortableManager

        python_dir = tmp_path / "python" / "python312"
        python_dir.mkdir(parents=True)
        _write(
            tmp_path / "config.json",
            {
                "installations": {
                    "3.12": {
                        "path": str(python_dir),
                        "python_exe": str(python_dir / "python.exe"),
                        "pip_exe": str(python_dir / "pip.exe"),
                        "is_installed": True,
                    }
                },
                "default_version": "3.12",
            },
            encoding,
        )

        manager = PythonPortableManager(base_dir=tmp_path)

        assert "3.12" in manager.installations
        assert manager.installations["3.12"].path == python_dir
