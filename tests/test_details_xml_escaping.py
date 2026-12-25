# -*- coding: utf-8 -*-
"""``details.xml`` fabricado por la instalación y por el editor ``.mexf``.

Los dos caminos construyen el XML interpolando cadenas. Un nombre con ``&`` o
``<`` lo dejaba mal formado, así que el ``updater.py`` instalado no podía leer
la identidad y no comprobaba actualizaciones. El de la carpeta instalada además
perdía la marca temporal y la versión dejaba de ser la canónica
``vX.x[.z]-YY.MM-HH.MM`` (R-7a2c9f53).
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from lib.coreUpdater.installer import install_folder_to_apps, write_missing_details_xml

CANONICAL_FOLDER = "Acme.demo.v1.2-26.12-06.03-Danenone"


def _fields(path: Path) -> dict:
    root = ET.parse(path).getroot()
    return {child.tag: (child.text or "") for child in root}


def _install(tmp_path: Path, folder_name: str) -> Path:
    folder = tmp_path / folder_name
    folder.mkdir()
    (folder / "demo.py").write_text("print('hola')\n", encoding="utf-8")
    ok, detail, target = install_folder_to_apps(folder, tmp_path / "apps")
    assert ok is True, detail
    return Path(target) / "details.xml"


def test_missing_details_xml_escapes_ampersand(tmp_path):
    details = _install(tmp_path, "Tom & Jerry")

    fields = _fields(details)
    assert fields["app"] == "Tom & Jerry"
    assert fields["name"] == "Tom & Jerry"
    assert fields["publisher"] == "Unknown"


def test_missing_details_xml_escapes_angle_brackets(tmp_path):
    details = _install(tmp_path, "A<B.app.v1.0-25.01-10.00-Danenone")

    fields = _fields(details)
    assert fields["publisher"] == "A<B"
    assert fields["app"] == "app"
    assert fields["platform"] == "Danenone"


def test_missing_details_xml_keeps_the_canonical_version_with_timestamp(tmp_path):
    details = _install(tmp_path, CANONICAL_FOLDER)

    fields = _fields(details)
    assert fields["version"] == "v1.2-26.12-06.03"
    assert fields["publisher"] == "Acme"
    assert fields["app"] == "demo"


def test_missing_details_xml_without_canonical_name_uses_the_base_version(tmp_path):
    details = _install(tmp_path, "Tom & Jerry")

    fields = _fields(details)
    assert fields["version"] == "v1.0"
    assert fields["platform"] == "Danenone"


def test_write_missing_details_xml_parses_for_any_folder_name(tmp_path):
    for name in ("Tom & Jerry", 'Comillas "raras"', "A<B", "app & <otro>"):
        target = tmp_path / name
        target.mkdir()
        assert write_missing_details_xml(target) is True
        assert _fields(target / "details.xml")["app"] == name


def test_write_missing_details_xml_does_not_overwrite(tmp_path):
    target = tmp_path / "Tom & Jerry"
    target.mkdir()
    original = "<app><app>propio</app></app>"
    (target / "details.xml").write_text(original, encoding="utf-8")

    assert write_missing_details_xml(target) is False
    assert (target / "details.xml").read_text(encoding="utf-8") == original


def test_compile_source_escapes_the_synthetic_details(tmp_path):
    from lib.blindcubeEngine.asksome_format import extract_asksome
    from lib.mexf_editor import compile_source

    source = (Path(__file__).resolve().parent.parent / "example.mexf").read_text(
        encoding="utf-8-sig"
    )
    output = compile_source(
        source,
        tmp_path / "editor.asksome",
        details={
            "publisher": "A & B",
            "app": "app<raro>",
            "name": "Tom & Jerry",
            "version": "v1.0-26.12-06.03",
            "platform": "AlphaCube",
        },
    )

    unpacked = tmp_path / "unpacked"
    extract_asksome(output, unpacked)
    fields = _fields(unpacked / "details.xml")
    assert fields["publisher"] == "A & B"
    assert fields["app"] == "app<raro>"
    assert fields["name"] == "Tom & Jerry"


def test_compile_source_default_details_still_compile(tmp_path):
    from lib.mexf_editor import compile_source

    source = (Path(__file__).resolve().parent.parent / "example.mexf").read_text(
        encoding="utf-8-sig"
    )
    output = compile_source(source, tmp_path / "editor.asksome")

    assert output.is_file()
