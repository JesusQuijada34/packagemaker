# -*- coding: utf-8 -*-
"""La carpeta de proyectos con ``~`` se guarda expandida.

Antes, escribir ``~/proyectos`` en Configuración (GUI o TUI) guardaba la cadena
literal y ``os.makedirs`` creaba un directorio llamado ``~`` dentro del
directorio de trabajo. El CLI y la TUI usaban después rutas distintas: la TUI
expandía ``~`` al leer, pero ``BASE_DIR``/``create`` no, así que el proyecto
aparecía en otro sitio. R-5f2c8a41.
"""

import json
import os
from pathlib import Path

from lib import pm_data
from lib.file_ops import expand_user_path


def _store(tmp_path: Path) -> pm_data.PMDataStore:
    return pm_data.PMDataStore(tmp_path / "pm.data")


class TestSetUserExpandsPaths:
    def test_base_dir_with_tilde_is_stored_expanded(self, tmp_path):
        store = _store(tmp_path)
        store.set_user("base_dir", "~/proyectos")

        assert store.get_user("base_dir") == os.path.expanduser("~/proyectos")

    def test_fluthin_apps_with_tilde_is_stored_expanded(self, tmp_path):
        store = _store(tmp_path)
        store.set_user("fluthin_apps", "~/apps")

        assert store.get_user("fluthin_apps") == os.path.expanduser("~/apps")

    def test_absolute_path_is_untouched(self, tmp_path):
        store = _store(tmp_path)
        absolute = str(tmp_path / "proyectos")
        store.set_user("base_dir", absolute)

        assert store.get_user("base_dir") == absolute

    def test_expansion_survives_save_and_reload(self, tmp_path):
        store = _store(tmp_path)
        store.set_user("base_dir", "~/proyectos")
        assert store.save()

        reloaded = pm_data.PMDataStore(tmp_path / "pm.data")
        assert reloaded.get_user("base_dir") == os.path.expanduser("~/proyectos")


class TestExistingConfigIsMigrated:
    def test_legacy_output_expands_a_tilde_stored_on_disk(self, tmp_path):
        path = tmp_path / "pm.data"
        path.write_text(
            json.dumps({"user": {"base_dir": "~/viejo", "fluthin_apps": "~/apps"}}),
            encoding="utf-8",
        )
        store = pm_data.PMDataStore(path)

        config = store.to_legacy_app_config()

        assert config["BASE_DIR"] == os.path.expanduser("~/viejo")
        assert config["Fluthin_APPS"] == os.path.expanduser("~/apps")

    def test_load_merged_normalizes_the_stored_value(self, tmp_path, monkeypatch):
        store = _store(tmp_path)
        store._data["user"]["base_dir"] = "~/viejo"
        legacy = tmp_path / "settings.json"
        monkeypatch.setattr(pm_data, "_store", store)

        config = pm_data.load_merged_app_config(legacy_config_path=legacy)

        expected = os.path.expanduser("~/viejo")
        assert config["BASE_DIR"] == expected
        assert store.get_user("base_dir") == expected


class TestEnsureConfigDirectories:
    def test_creates_the_expanded_folder_not_a_literal_tilde(self, tmp_path, monkeypatch):
        from packagemaker import ensure_config_directories

        home = tmp_path / "home"
        home.mkdir()
        monkeypatch.setenv("HOME", str(home))
        monkeypatch.setenv("USERPROFILE", str(home))
        work = tmp_path / "work"
        work.mkdir()
        monkeypatch.chdir(work)

        assert ensure_config_directories("~/proyectos") is None

        assert (home / "proyectos").is_dir()
        assert not (work / "~").exists()

    def test_expand_user_path_ignores_empty_values(self):
        assert expand_user_path("") == ""
        assert expand_user_path(None) == ""
        assert expand_user_path("   ") == ""


class TestTuiConfigSavesExpandedFolder:
    def test_tui_config_persists_the_real_folder(self, tmp_path, monkeypatch):
        from unittest.mock import patch

        from lib import tui

        store = _store(tmp_path)
        monkeypatch.setenv("HOME", str(tmp_path / "home"))
        monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))

        with patch("lib.tui._clear"), patch("lib.tui._banner"), \
             patch("lib.tui._info"), patch("lib.tui._ok"), \
             patch("lib.tui._err"), patch("lib.tui._warn"), \
             patch("lib.tui._pause"), \
             patch("lib.tui._prompt", return_value="~/proyectos"), \
             patch("lib.tui._prompt_choice", return_value=0), \
             patch("lib.tui._prompt_bool", return_value=True), \
             patch("lib.i18n.get_available_languages", return_value=[("es", "Español")]), \
             patch("lib.pm_data.get_pm_data", return_value=store):
            tui._screen_config()

        assert store.get_user("base_dir") == os.path.expanduser("~/proyectos")
