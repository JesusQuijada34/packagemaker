# -*- coding: utf-8 -*-
"""La versión de la aplicación no depende del directorio de trabajo.

``get_app_version()`` leía ``details.xml`` desde ``os.getcwd()``. Al arrancar
la GUI desde otra carpeta el título quedaba «Influent Package Maker vNot
available» y la TUI mostraba «3.x»; al arrancar dentro de un proyecto se veía la
versión del proyecto. La versión de la aplicación debe salir siempre de su
propio ``details.xml`` (bundle congelado, módulo o, como último respaldo, CWD).
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _canonical_version() -> str:
    root = ET.parse(REPO_ROOT / "details.xml").getroot()
    return (root.findtext("version") or "").strip().lstrip("vV")


def _write_details(path: Path, version: str) -> None:
    path.write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f"<app><version>{version}</version></app>\n",
        encoding="utf-8",
    )


def test_version_does_not_depend_on_the_working_directory(tmp_path, monkeypatch):
    import packagemaker

    monkeypatch.chdir(tmp_path)
    assert packagemaker.get_app_version() == _canonical_version()


def test_cwd_details_xml_does_not_override_the_app_version(tmp_path, monkeypatch):
    import packagemaker

    _write_details(tmp_path / "details.xml", "v9.9-99.99-99.99")
    monkeypatch.chdir(tmp_path)
    assert packagemaker.get_app_version() == _canonical_version()


def test_tui_banner_uses_the_app_version_from_any_directory(tmp_path, monkeypatch):
    from lib import tui

    monkeypatch.chdir(tmp_path)
    assert tui._get_version() == _canonical_version()


def test_missing_details_xml_returns_the_fallback(tmp_path, monkeypatch):
    from lib import app_version

    monkeypatch.setattr(app_version, "details_xml_roots", lambda: [tmp_path])
    assert app_version.read_app_version() == "Not available"
    assert app_version.read_app_version(fallback="3.x") == "3.x"


def test_malformed_details_xml_falls_through_to_the_next_root(tmp_path, monkeypatch):
    from lib import app_version

    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "details.xml").write_text("<app><version>", encoding="utf-8")
    monkeypatch.setattr(
        app_version, "details_xml_roots", lambda: [broken, REPO_ROOT]
    )
    assert app_version.read_app_version() == _canonical_version()


def test_frozen_bundle_details_xml_is_used_first(tmp_path, monkeypatch):
    from lib import app_version

    bundle = tmp_path / "_MEIPASS"
    bundle.mkdir()
    _write_details(bundle / "details.xml", "v7.7-77.77-77.77")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(bundle), raising=False)
    assert app_version.read_app_version() == "7.7-77.77-77.77"
