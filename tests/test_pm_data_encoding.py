# -*- coding: utf-8 -*-
"""``data/pm.data`` se lee con su codificación real (R-4d7b1a96 bis).

El archivo es editable a mano, así que puede acabar guardado por el Bloc de
notas como «UTF-8 con BOM» o «Unicode» (UTF-16). Leerlo siempre como UTF-8
descartaba el contenido en silencio: ``json`` responde ``Unexpected UTF-8 BOM``
o salta ``UnicodeDecodeError``, ``load()`` caía a ``{}`` y el siguiente
``save()`` sobrescribía el archivo con los valores por defecto, borrando el
idioma, las carpetas y la sesión de GitHub del usuario.
"""

import json
import sys
from pathlib import Path
from unittest.mock import patch

from lib import pm_data

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

USER = {
    "language": "en",
    "base_dir": "/home/ana/proyectos",
    "github_token": "gho_token_de_prueba",
}


def _write_pm_data(path: Path, encoding: str) -> None:
    payload = {
        "schema_version": 1,
        "user": dict(USER),
        "readonly": {},
        "translation_cache": {},
    }
    path.write_text(json.dumps(payload, indent=2), encoding=encoding)


def _assert_user_kept(store: pm_data.PMDataStore) -> None:
    assert store.get_user("language") == "en"
    assert store.get_user("base_dir") == USER["base_dir"]
    assert store.get_user("github_token") == USER["github_token"]


class TestPmDataEncoding:
    def test_pm_data_saved_with_bom_keeps_the_user_preferences(self, tmp_path):
        path = tmp_path / "pm.data"
        _write_pm_data(path, "utf-8-sig")
        assert path.read_bytes().startswith(b"\xef\xbb\xbf")

        _assert_user_kept(pm_data.PMDataStore(path))

    def test_pm_data_saved_in_utf16_keeps_the_user_preferences(self, tmp_path):
        path = tmp_path / "pm.data"
        _write_pm_data(path, "utf-16")

        _assert_user_kept(pm_data.PMDataStore(path))

    def test_saving_after_loading_a_bom_file_does_not_reset_it(self, tmp_path):
        path = tmp_path / "pm.data"
        _write_pm_data(path, "utf-8-sig")

        store = pm_data.PMDataStore(path)
        assert store.save()
        _assert_user_kept(pm_data.PMDataStore(path))


class TestLegacySettingsEncoding:
    def test_legacy_settings_with_bom_are_still_migrated(self, tmp_path):
        legacy = tmp_path / "settings.json"
        legacy.write_text(
            json.dumps({"BASE_DIR": "/home/ana/proyectos", "LANGUAGE": "EN"}),
            encoding="utf-8-sig",
        )
        store = pm_data.PMDataStore(tmp_path / "pm.data")

        with patch.object(pm_data, "_store", store):
            config = pm_data.load_merged_app_config(legacy_config_path=legacy)

        assert config["BASE_DIR"] == "/home/ana/proyectos"
        assert config["LANGUAGE"] == "en"
        assert store.get_user("base_dir") == "/home/ana/proyectos"
