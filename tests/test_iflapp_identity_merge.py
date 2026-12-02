# -*- coding: utf-8 -*-
"""La identidad de la cabecera se completa con el ``details.xml`` en claro.

El paquete del propio repositorio se empaqueta con una identidad parcial (sin
``author``), pero la cabecera sí lleva el ``details.xml`` con el autor. El lector
devolvía el autor vacío porque se rendía en cuanto encontraba un campo plano:
``--inspect`` mostraba «Autor :» en blanco para un paquete que lo declara.
"""

from pathlib import Path

from lib.blindcubeEngine.iflapp_format import pack_iflapp
from lib.blindcubeEngine.iflapp_reader import IflappReader, read_iflapp_header

DETAILS = """<?xml version="1.0" encoding="UTF-8"?>
<app>
  <publisher>Influent</publisher>
  <app>packagemaker</app>
  <name>Package Maker</name>
  <author>JesusQuijada34</author>
  <version>v3.2.7-26.05-20.13</version>
  <platform>AlphaCube</platform>
</app>
"""

PARTIAL_IDENTITY = {
    "publisher": "Influent",
    "app": "packagemaker",
    "name": "Package Maker",
    "version": "v3.2.7-26.05-20.13",
    "platform": "AlphaCube",
}


def _pack(tmp_path: Path, identity=None) -> Path:
    package = tmp_path / "pkg"
    (package / "app").mkdir(parents=True)
    (package / "details.xml").write_text(DETAILS, encoding="utf-8")
    (package / "app" / "app-icon.ico").write_bytes(b"\x00\x00\x01\x00ICON")
    output = tmp_path / "influent.packagemaker.v3.2.7-26.05-20.13-AlphaCube.iflapp"
    pack_iflapp(package, output, identity=identity)
    return output


def test_partial_identity_is_completed_from_details(tmp_path):
    header = read_iflapp_header(_pack(tmp_path, PARTIAL_IDENTITY))
    identity = header.identity()

    assert identity["publisher"] == "Influent"
    assert identity["author"] == "JesusQuijada34"
    assert identity["version"] == "v3.2.7-26.05-20.13"


def test_explicit_identity_wins_over_details(tmp_path):
    identity = dict(PARTIAL_IDENTITY, name="Nombre explícito")
    header = read_iflapp_header(_pack(tmp_path, identity))

    assert header.identity()["name"] == "Nombre explícito"
    assert header.identity()["author"] == "JesusQuijada34"


def test_summary_shows_the_author_of_the_package(tmp_path):
    summary = IflappReader(_pack(tmp_path, PARTIAL_IDENTITY)).summary()
    assert "JesusQuijada34" in summary


def test_header_without_flat_fields_still_reads_details(tmp_path):
    identity = read_iflapp_header(_pack(tmp_path, None)).identity()
    assert identity["author"] == "JesusQuijada34"
    assert identity["publisher"] == "Influent"
