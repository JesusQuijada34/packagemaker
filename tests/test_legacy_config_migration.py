# -*- coding: utf-8 -*-
"""La migración del ``config/settings.json`` antiguo ocurre una sola vez.

El archivo legado se importaba en cada arranque, así que un usuario que después
cambiaba el idioma, las carpetas o la apariencia veía volver los valores del
archivo antiguo al reiniciar. Además la ruta se resolvía desde ``os.getcwd()``,
de modo que arrancar PackageMaker desde otra carpeta leía (o ignoraba) el
``settings.json`` equivocado.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from lib import pm_data

ROOT = Path(__file__).resolve().parents[1]


def _load(store, legacy):
    with patch.object(pm_data, "_store", store):
        return pm_data.load_merged_app_config(legacy_config_path=legacy)


def _store(tmp_path):
    return pm_data.PMDataStore(tmp_path / "pm.data")


def _write_legacy(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")


class TestMigrationRunsOnce:
    def test_user_change_after_migration_is_not_overwritten(self, tmp_path):
        legacy = tmp_path / "settings.json"
        _write_legacy(legacy, {"LANGUAGE": "es", "DISPLAY_MODE": "GhostBlur (Cristal)"})
        store = _store(tmp_path)

        assert _load(store, legacy)["LANGUAGE"] == "es"

        store.set_user("language", "en")
        store.set_user("display_mode", "Solid")
        store.save()

        config = _load(store, legacy)
        assert config["LANGUAGE"] == "en"
        assert config["DISPLAY_MODE"] == "Solid"
        assert store._data[pm_data.LEGACY_MIGRATION_KEY]

    def test_missing_legacy_file_does_not_block_a_later_migration(self, tmp_path):
        legacy = tmp_path / "settings.json"
        store = _store(tmp_path)

        _load(store, legacy)
        assert pm_data.LEGACY_MIGRATION_KEY not in store._data

        _write_legacy(legacy, {"LANGUAGE": "fr"})
        assert _load(store, legacy)["LANGUAGE"] == "fr"

    def test_broken_legacy_file_is_retried_after_repair(self, tmp_path):
        legacy = tmp_path / "settings.json"
        legacy.write_text("{ esto no es json", encoding="utf-8")
        store = _store(tmp_path)

        assert _load(store, legacy)["LANGUAGE"] == pm_data.DEFAULT_USER["language"]
        assert pm_data.LEGACY_MIGRATION_KEY not in store._data

        _write_legacy(legacy, {"LANGUAGE": "pt"})
        assert _load(store, legacy)["LANGUAGE"] == "pt"

    def test_non_object_legacy_file_is_not_marked(self, tmp_path):
        legacy = tmp_path / "settings.json"
        legacy.write_text("[1, 2, 3]", encoding="utf-8")
        store = _store(tmp_path)

        assert _load(store, legacy)["LANGUAGE"] == pm_data.DEFAULT_USER["language"]
        assert pm_data.LEGACY_MIGRATION_KEY not in store._data


class TestLegacyPath:
    def test_path_ignores_working_directory(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        expected = ROOT / "config" / "settings.json"
        assert pm_data.legacy_settings_path() == expected

    def test_main_module_uses_the_app_root_path(self, tmp_path):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(ROOT)
        env.setdefault("QT_QPA_PLATFORM", "offscreen")
        completed = subprocess.run(
            [sys.executable, "-c", "import packagemaker; print(packagemaker.CONFIG_FILE)"],
            cwd=str(tmp_path),
            capture_output=True,
            text=True,
            timeout=180,
            env=env,
        )
        assert completed.returncode == 0, completed.stderr
        assert Path(completed.stdout.strip()) == ROOT / "config" / "settings.json"


if __name__ == "__main__":
    pytest.main([__file__])
