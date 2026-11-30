# -*- coding: utf-8 -*-
"""Arranque: las fuentes se enumeran y verifican una sola vez.

En un equipo de 2 núcleos la fase «fuente» del arranque costaba 1,23 s
(issue #29). La causa era trabajo repetido: ``app_font()`` se resuelve tres
veces al arrancar y cada resolución enumeraba todas las familias instaladas
(``QFontDatabase.families()``, la llamada más cara en Windows) y releía y
hasheaba los ~4 MB de fuentes en caché. Estas pruebas fijan el contrato: una
enumeración por proceso, un hash por archivo y re-escaneo sólo si la caché
cambia.
"""

import hashlib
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
def clean_font_caches(monkeypatch):
    """Arranca cada prueba con las cachés de fuentes vacías."""
    monkeypatch.setattr(font_manager, "_scan_signature", None, raising=False)
    monkeypatch.setattr(font_manager, "_system_families", None, raising=False)
    monkeypatch.setattr(font_manager, "_registered_paths", set())
    monkeypatch.setattr(font_manager, "_loaded", {})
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


def test_startup_enumerates_font_families_once(qt_app, clean_font_caches, monkeypatch):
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

    assert len(calls) == 1, "la enumeración de familias debe hacerse una sola vez"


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
