# -*- coding: utf-8 -*-
"""Regresión: los catálogos ``lang/*.json`` se leen con su codificación real.

Un catálogo se edita como un documento de texto (un traductor, o el propio
usuario retocando una cadena) y acaba guardado como «UTF-8 con BOM» o como
«Unicode» (UTF-16, el valor por omisión de PowerShell). Leído siempre como
UTF-8, el catálogo se descartaba entero: ``lib/i18n.py`` lo tragaba con un
``except Exception`` y toda la interfaz mostraba la clave cruda
(``sidebar.create_project``), y en ``lib/live_i18n.py`` el ``UnicodeDecodeError``
—que es ``ValueError``, no ``JSONDecodeError``— escapaba desde
``_canonical_keys()``, así que la retraducción en vivo abortaba.
"""

import json
import shutil
from pathlib import Path

import pytest

from lib import i18n as i18n_module
from lib import live_i18n

REPO_ROOT = Path(__file__).resolve().parent.parent
LANG_DIR = REPO_ROOT / "lang"


def _build_lang_tree(tmp_path: Path, utf16=(), bom=(), arrays=()) -> Path:
    target = tmp_path / "lang"
    target.mkdir()
    for source in LANG_DIR.glob("*.json"):
        shutil.copy2(source, target / source.name)
    for code in utf16:
        path = target / f"{code}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-16")
    for code in bom:
        path = target / f"{code}.json"
        path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    for code in arrays:
        (target / f"{code}.json").write_text("[1, 2, 3]", encoding="utf-8")
    return target


@pytest.fixture
def catalogs(monkeypatch, tmp_path):
    """Sustituye la carpeta de catálogos y restaura el estado global al final."""
    saved = {
        "flat_es": i18n_module.i18n._flat_es,
        "translation_cache": dict(i18n_module._translation_cache),
        "flat_cache": dict(i18n_module._flat_cache),
        "index": live_i18n._INDEX_CACHE,
        "templates": live_i18n._TEMPLATE_CACHE,
        "key_texts": live_i18n._KEY_TEXTS_CACHE,
    }

    def install(*, utf16=(), bom=(), arrays=()) -> Path:
        lang_dir = _build_lang_tree(tmp_path, utf16=utf16, bom=bom, arrays=arrays)
        monkeypatch.setattr(i18n_module, "_get_lang_dir", lambda: str(lang_dir))
        monkeypatch.setattr(live_i18n, "_lang_dir", lambda: lang_dir)
        i18n_module._translation_cache.clear()
        i18n_module._flat_cache.clear()
        live_i18n._INDEX_CACHE = None
        live_i18n._TEMPLATE_CACHE = None
        live_i18n._KEY_TEXTS_CACHE = None
        return lang_dir

    yield install

    i18n_module.i18n._flat_es = saved["flat_es"]
    i18n_module._translation_cache.clear()
    i18n_module._translation_cache.update(saved["translation_cache"])
    i18n_module._flat_cache.clear()
    i18n_module._flat_cache.update(saved["flat_cache"])
    live_i18n._INDEX_CACHE = saved["index"]
    live_i18n._TEMPLATE_CACHE = saved["templates"]
    live_i18n._KEY_TEXTS_CACHE = saved["key_texts"]


def test_unicode_catalog_still_translates(catalogs):
    catalogs(utf16=("es",))
    assert i18n_module._flat_catalog("es")["app.main_menu"] == "Menú Principal"
    assert i18n_module.tr("app.main_menu") == "Menú Principal"


def test_catalog_with_bom_still_translates(catalogs):
    catalogs(bom=("es",))
    assert i18n_module._flat_catalog("es")["app.main_menu"] == "Menú Principal"
    assert i18n_module.tr("app.main_menu") == "Menú Principal"


def test_secondary_language_catalog_reads_its_own_encoding(catalogs):
    catalogs(utf16=("en",), bom=("de",))
    assert i18n_module._flat_catalog("en")["app.main_menu"] == "Main Menu"
    assert i18n_module._flat_catalog("de")["app.title"] == "Influent Package Maker"


def test_live_index_reads_unicode_catalog(catalogs):
    catalogs(utf16=("es",))
    assert live_i18n.reverse_index()["Menú Principal"] == "app.main_menu"


def test_headless_language_reads_unicode_catalog(catalogs):
    catalogs(utf16=("en",))
    manager = i18n_module.i18n
    previous_lang = manager._current_lang
    try:
        assert manager.initialize_headless("en") == "en"
        assert manager.translate("app.main_menu") == "Main Menu"
    finally:
        manager._current_lang = previous_lang


def test_live_key_texts_read_unicode_catalog(catalogs):
    catalogs(utf16=("es",))
    assert "Menú Principal" in live_i18n._key_texts()["app.main_menu"]


def test_catalog_that_is_not_an_object_is_ignored(catalogs):
    catalogs(arrays=("es",))
    assert i18n_module._flat_catalog("es") == {}
    # El catálogo inválido se salta sin reventar; los demás siguen sirviendo.
    assert live_i18n.reverse_index().get("Main Menu") == "app.main_menu"
