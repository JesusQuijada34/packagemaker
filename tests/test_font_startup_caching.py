# -*- coding: utf-8 -*-
"""Arranque: las fuentes se resuelven por familia y se verifican una sola vez.

En un equipo de 2 núcleos la fase «fuente» del arranque costaba 1,23 s
(issue #29). La causa era trabajo repetido: ``app_font()`` se resuelve tres
veces al arrancar y cada resolución enumeraba todas las familias instaladas
(``QFontDatabase.families()``, la llamada más cara en Windows) y releía y
hasheaba los ~4 MB de fuentes en caché. El ciclo 136 cambió la enumeración por
un sondeo ``QFontInfo`` por familia; en Windows cada sondeo resuelve la fuente
completa y la fase «fuente» pasó de 0,63 s a 13,79 s (issues #37 y #51). Estas
pruebas fijan el contrato actual: enumerar **una sola vez** por proceso, memo
por familia y re-escaneo sólo si la caché o las fuentes registradas cambian.
"""

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtGui import QFontDatabase  # noqa: E402

import lib.i18n as i18n  # noqa: E402
from lib import font_manager  # noqa: E402

_APP = None


def _ensure_app():
    """Qt aborta el proceso si la QApplication se recolecta a mitad de test."""
    global _APP
    if _APP is None:
        from PyQt6.QtWidgets import QApplication

        _APP = QApplication.instance() or QApplication(sys.argv)
    return _APP


@pytest.fixture(scope="session")
def qt_app():
    app = _ensure_app()
    i18n.i18n.initialize(app, "es")
    return app


@pytest.fixture()
def clean_font_caches(monkeypatch, tmp_path):
    """Arranca cada prueba con las cachés de fuentes vacías."""
    monkeypatch.setattr(font_manager, "_scan_signature", None, raising=False)
    monkeypatch.setattr(font_manager, "_system_families", None, raising=False)
    monkeypatch.setattr(font_manager, "_family_availability", {}, raising=False)
    monkeypatch.setattr(font_manager, "_registered_paths", set())
    monkeypatch.setattr(font_manager, "_registered_families", {})
    monkeypatch.setattr(font_manager, "_loaded", {})
    # La preferencia persistida entre arranques también se aísla: un archivo
    # real en ``data/fonts`` haría que la prueba dependiera del equipo.
    monkeypatch.setattr(
        font_manager, "preference_cache_path", lambda: tmp_path / "preferences.json"
    )
    return font_manager


@pytest.fixture()
def fake_cache(tmp_path, monkeypatch, clean_font_caches):
    """Caché temporal con una fuente válida descrita por el registro."""
    root = tmp_path / "install"
    (root / "lib").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(font_manager, "__file__", str(root / "lib" / "font_manager.py"))

    content = b"fuente de prueba para la cache"
    path = font_manager.font_cache_dir(create=True) / "fake.ttf"
    path.write_bytes(content)
    spec = font_manager.FontSpec(
        key="fake",
        family="Fake Sans",
        filename="fake.ttf",
        sha256=hashlib.sha256(content).hexdigest(),
        size=len(content),
        license="OFL-1.1",
        license_url="",
    )
    monkeypatch.setattr(font_manager, "FONT_REGISTRY", {"fake": spec})
    return path


def test_startup_enumerates_font_families_at_most_once(
    qt_app, clean_font_caches, monkeypatch
):
    calls = []
    original = QFontDatabase.families
    monkeypatch.setattr(
        QFontDatabase,
        "families",
        staticmethod(lambda *a, **k: calls.append(1) or original()),
    )

    import packagemaker as pm

    pm.app_font()
    pm.app_font()
    pm.code_font()

    assert len(calls) == 1, (
        "el arranque resuelve la tipografía varias veces y debe enumerar las "
        "familias una sola vez por proceso; sondear cada familia con QFontInfo "
        "llevó la fase «fuente» de 0,63 s a 13,79 s en Windows (issues #37/#51)"
    )


def test_each_cached_font_is_hashed_once(qt_app, fake_cache, monkeypatch):
    verifications = []
    original = font_manager.verify_file
    monkeypatch.setattr(
        font_manager,
        "verify_file",
        lambda path, digest: verifications.append(path) or original(path, digest),
    )

    font_manager.load_cached_fonts()
    font_manager.load_cached_fonts()

    assert len(verifications) == 1, "la segunda llamada no debe releer la fuente"


def test_a_new_cached_font_triggers_a_new_scan(qt_app, fake_cache, monkeypatch):
    verifications = []
    original = font_manager.verify_file
    monkeypatch.setattr(
        font_manager,
        "verify_file",
        lambda path, digest: verifications.append(path) or original(path, digest),
    )
    font_manager.load_cached_fonts()
    assert len(verifications) == 1

    content = b"segunda fuente de prueba"
    second = font_manager.font_cache_dir() / "second.ttf"
    second.write_bytes(content)
    second_spec = font_manager.FontSpec(
        key="second",
        family="Second Sans",
        filename="second.ttf",
        sha256=hashlib.sha256(content).hexdigest(),
        size=len(content),
        license="OFL-1.1",
        license_url="",
    )
    monkeypatch.setattr(
        font_manager, "FONT_REGISTRY", {**font_manager.FONT_REGISTRY, "second": second_spec}
    )

    font_manager.load_cached_fonts()

    assert len(verifications) == 3, "un archivo nuevo invalida la firma y re-escanea"


def test_registering_a_font_invalidates_the_family_cache(
    qt_app, clean_font_caches, monkeypatch, tmp_path
):
    calls = []
    original = QFontDatabase.families
    monkeypatch.setattr(
        QFontDatabase,
        "families",
        staticmethod(lambda *a, **k: calls.append(1) or original()),
    )
    font_manager.installed_system_families()
    font_manager.installed_system_families()
    assert len(calls) == 1, "la segunda consulta debe salir de la caché"

    font = tmp_path / "registered.ttf"
    font.write_bytes(b"x")
    monkeypatch.setattr(QFontDatabase, "addApplicationFont", staticmethod(lambda path: 7))
    monkeypatch.setattr(
        QFontDatabase, "applicationFontFamilies", staticmethod(lambda font_id: ["Fake Sans"])
    )

    assert font_manager.register_font_file(font) == "Fake Sans"
    font_manager.installed_system_families()

    assert len(calls) == 2, "una familia nueva debe re-enumerar"


def test_registering_the_same_font_twice_returns_its_family(
    qt_app, clean_font_caches, monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr(
        QFontDatabase,
        "addApplicationFont",
        staticmethod(lambda path: calls.append(path) or 7),
    )
    monkeypatch.setattr(
        QFontDatabase,
        "applicationFontFamilies",
        staticmethod(lambda font_id: ["Fake Sans"]),
    )
    font = tmp_path / "registered.ttf"
    font.write_bytes(b"x")

    assert font_manager.register_font_file(font) == "Fake Sans"
    assert font_manager.register_font_file(font) == "Fake Sans", (
        "un archivo ya registrado debe seguir devolviendo su familia"
    )
    assert len(calls) == 1, "no se debe volver a registrar el mismo archivo"


def test_family_available_matches_installed_families(
    qt_app, clean_font_caches, monkeypatch
):
    from PyQt6.QtGui import QFont, QFontInfo

    existing = QFontInfo(QFont("sans-serif")).family()
    assert font_manager.family_available(existing)
    assert not font_manager.family_available("PackageMaker Missing Font 98765")


def test_family_available_is_memoized_per_family(
    qt_app, clean_font_caches, monkeypatch
):
    calls = []

    def fake_installed():
        calls.append(1)
        return {"dejavu sans", "fake sans"}

    monkeypatch.setattr(font_manager, "installed_system_families", fake_installed)

    for _ in range(3):
        assert font_manager.family_available("DejaVu Sans")
        assert font_manager.family_available("dejavu sans")
        assert font_manager.family_available("Fake Sans")
        assert not font_manager.family_available("Missing Sans")

    assert len(calls) == 3, (
        "cada familia única se consulta una sola vez: el arranque resuelve la "
        "tipografía dos veces y no debe repetir el sondeo"
    )


def test_repeated_resolution_enumerates_once(qt_app, clean_font_caches, monkeypatch):
    calls = []
    original = QFontDatabase.families
    monkeypatch.setattr(
        QFontDatabase,
        "families",
        staticmethod(lambda *a, **k: calls.append(1) or original()),
    )

    for _ in range(3):
        family = font_manager.resolve_family(font_manager.UI_PREFERENCE, kind="ui")
        assert family is None or isinstance(family, str)

    assert len(calls) == 1, "resolver la familia no debe re-enumerar en cada llamada"


def test_registering_a_font_invalidates_the_family_memo(
    qt_app, clean_font_caches, monkeypatch, tmp_path
):
    monkeypatch.setattr(font_manager, "installed_system_families", lambda: set())
    assert not font_manager.family_available("Fake Sans")

    monkeypatch.setattr(
        font_manager, "installed_system_families", lambda: {"fake sans"}
    )
    assert not font_manager.family_available("Fake Sans"), (
        "el memo conserva el resultado anterior hasta que se registre la fuente"
    )

    font = tmp_path / "registered.ttf"
    font.write_bytes(b"x")
    monkeypatch.setattr(QFontDatabase, "addApplicationFont", staticmethod(lambda path: 7))
    monkeypatch.setattr(
        QFontDatabase, "applicationFontFamilies", staticmethod(lambda font_id: ["Fake Sans"])
    )

    assert font_manager.register_font_file(font) == "Fake Sans"
    assert font_manager.family_available("Fake Sans"), (
        "registrar una fuente debe invalidar el memo de familias"
    )


def test_a_remembered_family_skips_the_next_enumeration(
    qt_app, clean_font_caches, monkeypatch
):
    """El segundo arranque no debe enumerar el catálogo si la familia sigue igual."""
    from lib import fluent_theme

    calls = []
    original = QFontDatabase.families

    def fake_families(*_args, **_kwargs):
        calls.append(1)
        return list(original()) + ["Roboto"]

    monkeypatch.setattr(QFontDatabase, "families", staticmethod(fake_families))

    first = fluent_theme.preferred_ui_font()
    assert first.family() == "Roboto"
    assert len(calls) == 1
    assert font_manager.cached_resolved_family("ui") == "Roboto"

    # Simula un proceso nuevo: la memoria se vacía, el archivo no.
    monkeypatch.setattr(font_manager, "_system_families", None, raising=False)
    monkeypatch.setattr(font_manager, "_family_availability", {}, raising=False)

    second = fluent_theme.preferred_ui_font()
    assert second.family() == "Roboto"
    assert len(calls) == 1, (
        "la familia recordada evita la enumeración más cara de la fase «fuente»"
    )


def test_a_changed_font_cache_invalidates_the_remembered_family(
    qt_app, clean_font_caches, monkeypatch
):
    font_manager.remember_resolved_family("ui", "Roboto")
    assert font_manager.cached_resolved_family("ui") == "Roboto"

    monkeypatch.setattr(
        font_manager,
        "_cache_signature",
        lambda: (("roboto", "/otra/ruta", 10, 20),),
    )
    assert font_manager.cached_resolved_family("ui") is None, (
        "descargar o borrar una fuente debe forzar una nueva resolución"
    )


def test_an_expired_preference_is_resolved_again(qt_app, clean_font_caches):
    font_manager.remember_resolved_family("ui", "Roboto")
    path = font_manager.preference_cache_path()
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["ui"]["checked_at"] = 0
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert font_manager.cached_resolved_family("ui") is None


def test_a_corrupt_preference_file_is_ignored_and_replaced(
    qt_app, clean_font_caches
):
    path = font_manager.preference_cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{no es json", encoding="utf-8")

    assert font_manager.cached_resolved_family("ui") is None
    font_manager.remember_resolved_family("ui", "Roboto")
    assert font_manager.cached_resolved_family("ui") == "Roboto"


@pytest.mark.parametrize(
    "encode",
    [
        pytest.param(lambda text: text.encode("utf-16"), id="utf-16"),
        pytest.param(lambda text: text.encode("utf-8-sig"), id="utf-8-bom"),
    ],
)
def test_a_reencoded_preference_file_is_still_read(
    qt_app, clean_font_caches, encode
):
    """La caché guardada por un editor en UTF-16 o con BOM no debe perderse."""
    font_manager.remember_resolved_family("ui", "Roboto")
    path = font_manager.preference_cache_path()
    payload = json.loads(path.read_text(encoding="utf-8"))
    path.write_bytes(encode(json.dumps(payload, ensure_ascii=False)))

    assert font_manager.cached_resolved_family("ui") == "Roboto", (
        "un BOM o UTF-16 no debe forzar otra enumeración del catálogo"
    )
