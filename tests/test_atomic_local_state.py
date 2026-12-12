# -*- coding: utf-8 -*-
"""Los archivos de estado local se sustituyen de forma atómica (R-8e4c1a72).

``editor_config.json``, ``report_sent.json``, ``patch_state.json``,
``session.cache``, ``aide_history.json``, ``project_config.json`` y el
``config.json`` de los Python portables se escribían directo sobre el destino,
que se trunca antes de escribir. Un corte de energía, un cierre forzado o un
valor que ``json`` no puede serializar dejaba el archivo incompleto: el
arranque siguiente perdía los proyectos recientes, el intérprete elegido, el
editor de cada proyecto o los Python instalados, repetía reportes ya enviados,
volvía a anunciar el mismo parche o pedía la sesión de GitHub otra vez.

Todas las escrituras pasan por ``file_ops.write_json_atomic`` /
``write_bytes_atomic``: temporal en la misma carpeta, ``fsync`` y reemplazo
atómico. Aquí se comprueba el contrato del ayudante y el de cada consumidor.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib import aide_history, file_ops, patch_watch, report_queue, session_cache  # noqa: E402

_APP = None


def _leftovers(directory: Path, expected: str) -> list:
    return sorted(p.name for p in directory.iterdir() if p.name != expected)


def _fail_replace(monkeypatch):
    def _boom(*_args, **_kwargs):
        raise OSError("destino bloqueado")

    monkeypatch.setattr(file_ops, "replace_file", _boom)


class TestAtomicHelpers:
    def test_bytes_round_trip_leaves_no_temp(self, tmp_path):
        target = tmp_path / "estado.bin"
        file_ops.write_bytes_atomic(target, b"contenido")

        assert target.read_bytes() == b"contenido"
        assert _leftovers(tmp_path, "estado.bin") == []

    def test_bytes_creates_the_parent_folder(self, tmp_path):
        target = tmp_path / "sub" / "estado.bin"
        file_ops.write_bytes_atomic(target, b"x")

        assert target.read_bytes() == b"x"

    def test_json_round_trip_leaves_no_temp(self, tmp_path):
        target = tmp_path / "estado.json"
        file_ops.write_json_atomic(target, {"a": 1})

        assert json.loads(target.read_text(encoding="utf-8")) == {"a": 1}
        assert _leftovers(tmp_path, "estado.json") == []

    def test_unserializable_payload_keeps_the_previous_file(self, tmp_path):
        target = tmp_path / "estado.json"
        file_ops.write_json_atomic(target, {"a": 1})
        before = target.read_text(encoding="utf-8")

        with pytest.raises(TypeError):
            file_ops.write_json_atomic(target, {"a": {"no", "serializable"}})

        assert target.read_text(encoding="utf-8") == before
        assert _leftovers(tmp_path, "estado.json") == []

    def test_replace_failure_keeps_the_previous_file(self, tmp_path, monkeypatch):
        target = tmp_path / "estado.json"
        file_ops.write_json_atomic(target, {"a": 1})
        before = target.read_text(encoding="utf-8")

        _fail_replace(monkeypatch)
        with pytest.raises(OSError):
            file_ops.write_json_atomic(target, {"a": 2})

        assert target.read_text(encoding="utf-8") == before
        assert _leftovers(tmp_path, "estado.json") == []


class TestPatchState:
    def test_write_state_merges_and_leaves_no_temp(self, tmp_path):
        target = tmp_path / "patch_state.json"
        assert patch_watch.write_state({"last_check": 1.0}, target) is True
        assert patch_watch.write_state({"last_remote": "abc"}, target) is True

        assert json.loads(target.read_text(encoding="utf-8")) == {
            "last_check": 1.0,
            "last_remote": "abc",
        }
        assert _leftovers(tmp_path, "patch_state.json") == []

    def test_write_state_failure_keeps_the_previous_state(self, tmp_path, monkeypatch):
        target = tmp_path / "patch_state.json"
        assert patch_watch.write_state({"last_check": 1.0}, target) is True
        before = target.read_text(encoding="utf-8")

        _fail_replace(monkeypatch)
        assert patch_watch.write_state({"last_check": 2.0}, target) is False

        assert target.read_text(encoding="utf-8") == before
        assert _leftovers(tmp_path, "patch_state.json") == []


class TestSentStore:
    def test_record_sent_writes_without_temp(self, tmp_path, monkeypatch):
        monkeypatch.setattr(report_queue, "_queue_path", lambda: tmp_path / "report_queue.json")

        report_queue.record_sent("huella")

        store = tmp_path / "report_sent.json"
        assert "huella" in json.loads(store.read_text(encoding="utf-8"))
        assert _leftovers(tmp_path, "report_sent.json") == []

    def test_record_sent_failure_keeps_the_previous_store(self, tmp_path, monkeypatch):
        monkeypatch.setattr(report_queue, "_queue_path", lambda: tmp_path / "report_queue.json")
        store = tmp_path / "report_sent.json"
        store.write_text(json.dumps({"previo": 1.0}), encoding="utf-8")

        _fail_replace(monkeypatch)
        report_queue.record_sent("nueva")

        assert json.loads(store.read_text(encoding="utf-8")) == {"previo": 1.0}
        assert report_queue.already_sent("nueva") is False
        assert _leftovers(tmp_path, "report_sent.json") == []


class TestSessionCache:
    def test_save_session_leaves_no_temp(self, tmp_path, monkeypatch):
        monkeypatch.setattr(session_cache, "_cache_path", lambda: tmp_path / "session.cache")

        assert session_cache.save_session("tok", {"login": "ana"}) is True
        assert session_cache.load_session() == ("tok", {"login": "ana"})
        assert _leftovers(tmp_path, "session.cache") == []

    def test_save_session_failure_keeps_the_previous_cache(self, tmp_path, monkeypatch):
        cache = tmp_path / "session.cache"
        monkeypatch.setattr(session_cache, "_cache_path", lambda: cache)
        assert session_cache.save_session("viejo", {"login": "ana"}) is True

        _fail_replace(monkeypatch)
        assert session_cache.save_session("nuevo", {"login": "bea"}) is False

        session_cache._forget_session()
        assert session_cache.load_session() == ("viejo", {"login": "ana"})
        assert _leftovers(tmp_path, "session.cache") == []


class TestAideHistory:
    def test_save_history_round_trips_without_temp(self, tmp_path, monkeypatch):
        monkeypatch.setattr(aide_history, "history_path", lambda: tmp_path / "aide_history.json")

        aide_history.save_history([("q", "a")], user="ana")

        assert aide_history.load_history("ana") == [("q", "a")]
        assert _leftovers(tmp_path, "aide_history.json") == []

    def test_save_history_failure_keeps_the_previous_history(self, tmp_path, monkeypatch):
        monkeypatch.setattr(aide_history, "history_path", lambda: tmp_path / "aide_history.json")
        aide_history.save_history([("q1", "a1")], user="ana")

        _fail_replace(monkeypatch)
        with pytest.raises(OSError):
            aide_history.save_history([("q2", "a2")], user="ana")

        assert aide_history.load_history("ana") == [("q1", "a1")]
        assert _leftovers(tmp_path, "aide_history.json") == []


class TestEditorConfig:
    @pytest.fixture()
    def dashboard_module(self):
        pytest.importorskip("PyQt6.QtWidgets")
        import lib.pm_dashboard as dashboard

        return dashboard

    @pytest.fixture()
    def window(self, dashboard_module, tmp_path, monkeypatch):
        from PyQt6.QtWidgets import QApplication

        global _APP
        _APP = QApplication.instance() or QApplication(sys.argv)
        path = tmp_path / "editor_config.json"
        monkeypatch.setattr(dashboard_module, "EDITOR_CONFIG_PATH", path)
        built = dashboard_module.DashboardWindow()
        yield built, path
        built.deleteLater()

    def test_save_config_replaces_atomically(self, window):
        built, path = window
        built.config["recent_projects"] = ["/uno", "/dos"]
        built.python_path = "/usr/bin/python3"

        assert built.save_config() is True

        assert json.loads(path.read_text(encoding="utf-8"))["recent_projects"] == [
            "/uno",
            "/dos",
        ]
        assert _leftovers(path.parent, "editor_config.json") == []

    def test_save_config_failure_keeps_the_previous_file(self, window, monkeypatch):
        built, path = window
        built.config["recent_projects"] = ["/uno"]
        assert built.save_config() is True
        before = path.read_text(encoding="utf-8")

        built.config["recent_projects"] = ["/dos"]
        built.config["imposible"] = {"conjunto"}
        assert built.save_config() is False

        assert path.read_text(encoding="utf-8") == before
        assert _leftovers(path.parent, "editor_config.json") == []


class TestProjectConfig:
    def _config(self, tmp_path):
        from lib.projectConfig import ProjectConfig

        config = ProjectConfig(str(tmp_path))
        return config, config.config_file

    def test_save_replaces_atomically(self, tmp_path):
        config, path = self._config(tmp_path)

        config.save_config({"projects": {"/uno": "code"}})

        assert json.loads(path.read_text(encoding="utf-8")) == {
            "projects": {"/uno": "code"}
        }
        assert _leftovers(path.parent, "project_config.json") == []

    def test_unserializable_value_keeps_the_previous_config(self, tmp_path):
        config, path = self._config(tmp_path)
        config.save_config({"projects": {"/uno": "code"}})
        before = path.read_text(encoding="utf-8")

        config.save_config({"projects": {"/dos": "vim"}, "imposible": {1, 2}})

        assert path.read_text(encoding="utf-8") == before
        assert config.get_project_editor("/uno") == "code"
        assert _leftovers(path.parent, "project_config.json") == []

    def test_replace_failure_keeps_the_previous_config(self, tmp_path, monkeypatch):
        config, path = self._config(tmp_path)
        config.save_config({"projects": {"/uno": "code"}})
        before = path.read_text(encoding="utf-8")

        _fail_replace(monkeypatch)
        config.save_config({"projects": {"/dos": "vim"}})

        assert path.read_text(encoding="utf-8") == before
        assert _leftovers(path.parent, "project_config.json") == []


class TestPortableManagerConfig:
    def _manager(self, tmp_path):
        pytest.importorskip("PyQt6.QtWidgets")
        from lib.python_portable_manager import PythonPortableManager

        return PythonPortableManager(base_dir=tmp_path)

    @staticmethod
    def _temps(directory: Path) -> list:
        return sorted(p.name for p in directory.iterdir() if p.name.endswith(".tmp"))

    def test_save_replaces_atomically(self, tmp_path):
        manager = self._manager(tmp_path)

        assert manager._save_config() is True

        payload = json.loads(manager.config_file.read_text(encoding="utf-8"))
        assert payload["installations"] == {}
        assert self._temps(tmp_path) == []

    def test_replace_failure_keeps_the_previous_config(self, tmp_path, monkeypatch):
        manager = self._manager(tmp_path)
        assert manager._save_config() is True
        before = manager.config_file.read_text(encoding="utf-8")

        _fail_replace(monkeypatch)
        assert manager._save_config() is False

        assert manager.config_file.read_text(encoding="utf-8") == before
        assert self._temps(tmp_path) == []
