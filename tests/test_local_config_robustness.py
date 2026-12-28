# -*- coding: utf-8 -*-
"""Configuraciones locales con forma no-objeto no deben tumbar la aplicación.

Regresiones de R-4e7c2b91 (caché de sesión e idioma) y R-9a3d6f20 (config del
editor y de «Abrir con»): un JSON válido que no era un objeto reventaba en
``.get()``/``.items()`` durante el arranque o al abrir un proyecto.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import lib.i18n as i18n  # noqa: E402
import lib.session_cache as session_cache  # noqa: E402


class TestSessionCacheShapes:
    def _write(self, tmp_path, payload, monkeypatch):
        monkeypatch.setattr(session_cache, "_cache_path", lambda: tmp_path / "session.cache")
        (tmp_path / "session.cache").write_bytes(
            session_cache._encrypt(json.dumps(payload).encode("utf-8"))
        )

    def test_non_object_payload_is_discarded(self, tmp_path, monkeypatch):
        self._write(tmp_path, ["no", "es", "un", "perfil"], monkeypatch)
        assert session_cache.load_session() is None

    def test_non_object_profile_falls_back_to_empty_dict(self, tmp_path, monkeypatch):
        self._write(tmp_path, {"token": "tok", "profile": ["login"]}, monkeypatch)
        assert session_cache.load_session() == ("tok", {})

    def test_valid_session_still_round_trips(self, tmp_path, monkeypatch):
        monkeypatch.setattr(session_cache, "_cache_path", lambda: tmp_path / "session.cache")
        assert session_cache.save_session("tok", {"login": "ana"})
        assert session_cache.load_session() == ("tok", {"login": "ana"})


class TestLanguageFileShapes:
    def test_transient_read_error_is_retried_instead_of_poisoning_the_catalog(
        self, tmp_path, monkeypatch
    ):
        """R-5c7e9a14: un fallo de lectura no deja el idioma vacío hasta reiniciar.

        ``_load_lang_file()`` memorizaba el catálogo vacío del fallo, así que un
        bloqueo transitorio (antivirus, actualización en curso) en la primera
        llamada dejaba toda la interfaz con la clave cruda. Ahora el fallo se
        recuerda sólo durante la ventana de reintento.
        """
        (tmp_path / "zz.json").write_text(
            '{"cli": {"err_generic": "Error"}}', encoding="utf-8"
        )
        monkeypatch.setattr(i18n, "_get_lang_dir", lambda: str(tmp_path))
        monkeypatch.setattr(i18n, "_translation_cache", {})
        monkeypatch.setattr(i18n, "_catalog_failures", {})
        real = i18n.read_json_tolerant
        attempts = []

        def flaky(path):
            attempts.append(path)
            if len(attempts) == 1:
                raise PermissionError(13, "denegado", str(path))
            return real(path)

        monkeypatch.setattr(i18n, "read_json_tolerant", flaky)

        assert i18n._load_lang_file("zz") == {}
        assert i18n._load_lang_file("zz") == {}  # sin reintento dentro de la ventana
        assert len(attempts) == 1

        i18n._catalog_failures["zz"] = 0.0  # la ventana de reintento ya venció
        assert i18n._flatten_translations(i18n._load_lang_file("zz")) == {
            "cli.err_generic": "Error"
        }
        assert len(attempts) == 2

    def test_non_object_language_file_is_ignored(self, tmp_path, monkeypatch):
        (tmp_path / "es.json").write_text("[]", encoding="utf-8")
        monkeypatch.setattr(i18n, "_get_lang_dir", lambda: str(tmp_path))
        monkeypatch.setattr(i18n, "_translation_cache", {})
        assert i18n._load_lang_file("es") == {}
        assert i18n._flatten_translations(i18n._load_lang_file("es")) == {}

    def test_nested_dictionary_still_flattens(self, tmp_path, monkeypatch):
        (tmp_path / "en.json").write_text('{"a": {"b": "B"}}', encoding="utf-8")
        monkeypatch.setattr(i18n, "_get_lang_dir", lambda: str(tmp_path))
        monkeypatch.setattr(i18n, "_translation_cache", {})
        assert i18n._flatten_translations(i18n._load_lang_file("en")) == {"a.b": "B"}

    def test_flatten_ignores_non_object(self):
        assert i18n._flatten_translations([1, 2]) == {}


class TestPortableManagerConfigShapes:
    def test_malformed_config_does_not_break_construction(self, tmp_path):
        pytest.importorskip("PyQt6.QtWidgets")
        from lib.python_portable_manager import PythonPortableManager

        payloads = [
            [],
            "texto",
            {"installations": []},
            {"installations": {"3.12": "x"}},
            {"installations": {"3.12": {"path": 1, "python_exe": 2, "pip_exe": 3}}},
        ]
        for payload in payloads:
            (tmp_path / "config.json").write_text(json.dumps(payload), encoding="utf-8")
            manager = PythonPortableManager(base_dir=tmp_path)
            assert manager.installations == {}

    def test_valid_installation_is_loaded(self, tmp_path):
        pytest.importorskip("PyQt6.QtWidgets")
        from lib.python_portable_manager import PythonPortableManager

        folder = tmp_path / "python" / "python312"
        (tmp_path / "config.json").write_text(
            json.dumps(
                {
                    "installations": {
                        "3.12": {
                            "path": str(folder),
                            "python_exe": str(folder / "python.exe"),
                            "pip_exe": str(folder / "pip.exe"),
                            "is_installed": True,
                            "size_mb": 12,
                        }
                    }
                }
            ),
            encoding="utf-8",
        )
        manager = PythonPortableManager(base_dir=tmp_path)
        assert manager.installations["3.12"].is_installed is True


class TestDashboardConfigShapes:
    def test_non_object_config_falls_back_to_defaults(self, tmp_path, monkeypatch):
        pytest.importorskip("PyQt6.QtWidgets")
        import lib.pm_dashboard as dashboard

        config_path = tmp_path / "editor_config.json"
        config_path.write_text("[]", encoding="utf-8")
        monkeypatch.setattr(dashboard, "EDITOR_CONFIG_PATH", config_path)
        window = dashboard.DashboardWindow()
        try:
            assert isinstance(window.config, dict)
            assert window.config["recent_projects"] == []
        finally:
            window.deleteLater()

    def test_non_list_recents_are_ignored(self, tmp_path, monkeypatch):
        pytest.importorskip("PyQt6.QtWidgets")
        import lib.pm_dashboard as dashboard

        config_path = tmp_path / "editor_config.json"
        config_path.write_text(json.dumps({"recent_projects": 5}), encoding="utf-8")
        monkeypatch.setattr(dashboard, "EDITOR_CONFIG_PATH", config_path)
        window = dashboard.DashboardWindow()
        try:
            assert window.recent_list.count() == 0
            window._add_to_recent(str(tmp_path))
            assert window.config["recent_projects"] == [str(tmp_path)]
        finally:
            window.deleteLater()

    def test_non_string_interpreter_is_ignored(self, tmp_path, monkeypatch):
        pytest.importorskip("PyQt6.QtWidgets")
        import lib.pm_dashboard as dashboard

        config_path = tmp_path / "editor_config.json"
        for payload in (123, ["x"], {"a": 1}):
            config_path.write_text(
                json.dumps({"default_interpreter": payload}), encoding="utf-8"
            )
            monkeypatch.setattr(dashboard, "EDITOR_CONFIG_PATH", config_path)
            window = dashboard.DashboardWindow()
            try:
                assert isinstance(window.python_path, str) and window.python_path
            finally:
                window.deleteLater()


class TestEditorConfigShapes:
    """El editor usa el mismo ``editor_config.json`` que el panel."""

    def test_non_object_config_is_ignored(self, tmp_path, monkeypatch):
        pytest.importorskip("PyQt6.QtWidgets")
        import pmCodeEditor

        config_path = tmp_path / "editor_config.json"
        for payload in ([], "texto", 42):
            config_path.write_text(json.dumps(payload), encoding="utf-8")
            monkeypatch.setattr(pmCodeEditor, "EDITOR_CONFIG_PATH", config_path)
            window = pmCodeEditor.EditorWindow()
            try:
                assert isinstance(window.python_path, str) and window.python_path
            finally:
                window.deleteLater()

    def test_non_string_interpreter_is_ignored(self, tmp_path, monkeypatch):
        pytest.importorskip("PyQt6.QtWidgets")
        import pmCodeEditor

        config_path = tmp_path / "editor_config.json"
        for payload in (["x"], {"a": 1}):
            config_path.write_text(
                json.dumps({"default_interpreter": payload}), encoding="utf-8"
            )
            monkeypatch.setattr(pmCodeEditor, "EDITOR_CONFIG_PATH", config_path)
            window = pmCodeEditor.EditorWindow()
            try:
                assert isinstance(window.python_path, str) and window.python_path
            finally:
                window.deleteLater()


class TestPMDataNumbers:
    """``pm.data`` admite números JSON no finitos (``1e400`` → ``inf``)."""

    def test_non_finite_numbers_fall_back_to_defaults(self, tmp_path):
        from lib.pm_data import PMDataStore

        path = tmp_path / "pm.data"
        path.write_text(
            json.dumps(
                {
                    "user": {
                        "sidebar_accent_width": 1e400,
                        "card_opacity": 1e400,
                        "dpi_scale": float("inf"),
                    }
                }
            ),
            encoding="utf-8",
        )
        store = PMDataStore(path)
        assert store.get_user_int("sidebar_accent_width", 3) == 3
        assert store.get_user_float("card_opacity", 0.08) == 0.08
        assert store.get_user_float("dpi_scale", 1.0) == 1.0

    def test_coercions_keep_valid_numbers_and_reject_non_finite(self):
        from lib.pm_data import coerce_float, coerce_int

        assert coerce_int("3.7", 9) == 3
        assert coerce_int(True, 9) == 1
        assert coerce_int(10**400, 9) == 10**400
        assert coerce_int(float("inf"), 9) == 9
        assert coerce_int(float("nan"), 9) == 9
        assert coerce_float("2.5", 1.0) == 2.5
        assert coerce_float(float("-inf"), 1.0) == 1.0
        assert int(coerce_float(1e400, 0.08) * 100) == 8


class TestProjectConfigShapes:
    def test_malformed_document_is_ignored(self, tmp_path):
        from lib.projectConfig import ProjectConfig

        config = ProjectConfig(str(tmp_path))
        for payload in ([], "texto", 42, {"projects": []}, {"editors": "x"}):
            config.config_file.write_text(json.dumps(payload), encoding="utf-8")
            assert config.get_project_editor("/proyecto") is None
            assert config.get_editor_path("code") is None
            config.set_project_editor("/proyecto", "code")
            config.set_editor_path("code", "/usr/bin/code")
            assert config.get_project_editor("/proyecto") == "code"
            assert config.get_editor_path("code") == "/usr/bin/code"
            config.remove_project_editor("/proyecto")
            assert config.get_project_editor("/proyecto") is None

    def test_windows_encodings_keep_the_config(self, tmp_path):
        from lib.projectConfig import ProjectConfig

        for encoding in ("utf-8-sig", "utf-16"):
            config = ProjectConfig(str(tmp_path))
            config.config_file.write_bytes(
                json.dumps({"projects": {"/uno": "code", "/dos": "vim"}}).encode(encoding)
            )
            assert config.get_project_editor("/uno") == "code"
            assert config.get_project_editor("/dos") == "vim"
            config.set_project_editor("/tres", "nano")
            assert config.get_project_editor("/uno") == "code"
            assert config.get_project_editor("/dos") == "vim"
            assert config.get_project_editor("/tres") == "nano"
            assert not config.config_file.read_bytes().startswith(b"\xef\xbb\xbf")
