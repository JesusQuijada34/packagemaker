# -*- coding: utf-8 -*-
"""Un ``.mexf`` guardado con BOM o en UTF-16 se lee, previsualiza e instala.

R-4d9f7a23: el documento ``.mexf`` lo escribe una persona en el Bloc de notas,
que guarda «UTF-8 con BOM» o «Unicode» (UTF-16) según la opción elegida. Leerlo
con ``read_text(encoding="utf-8-sig")`` hacía que la instalación, la
previsualización, el compilador, el debugger y el editor rechazaran un documento
válido con «El documento .mexf no está en UTF-8».
"""
import json

import pytest

import packagemaker
from lib.mexf_parser import MexfError, detect_mexf_format, parse_mexf

MAIN_MEXF = """format: mexf
version: 1
metadata:
  id: influent.demo
  name: Instalador Ñandú
  version: v1.0
runtime:
  launcher: argv
commands:
  - id: demo.hello
    executable: demo.exe
    args: ["--añadir"]
"""

LEGACY_JSON = {
    "version": "1.0",
    "app_name": "Legacy Ñandú",
    "app_id": "com.example.legacy",
    "extensions": [{"extension": ".iflapp", "open_command": "demo %1"}],
}

DETAILS_XML = """<?xml version="1.0" encoding="utf-8"?>
<app>
  <publisher>Influent</publisher>
  <app>demo</app>
  <name>Demo App</name>
  <version>v1.0-25.01-10.00</version>
  <author>JesusQuijada34</author>
  <platform>AlphaCube</platform>
</app>
"""

# Codificaciones que produce un editor de Windows al guardar un archivo de
# texto; todas tienen que dar el mismo documento.
ENCODINGS = {
    "utf-8": lambda text: text.encode("utf-8"),
    "utf-8-bom": lambda text: text.encode("utf-8-sig"),
    "utf-16": lambda text: text.encode("utf-16"),
    "utf-16-be": lambda text: b"\xfe\xff" + text.encode("utf-16-be"),
    "utf-16-le-sin-bom": lambda text: text.encode("utf-16-le"),
}


def _write(tmp_path, name: str, text: str, encoding: str):
    document = tmp_path / name
    document.write_bytes(ENCODINGS[encoding](text))
    return document


@pytest.mark.parametrize("encoding", list(ENCODINGS))
def test_parse_mexf_reads_the_document_whatever_its_encoding(tmp_path, encoding):
    document = _write(tmp_path, "main.mexf", MAIN_MEXF, encoding)

    assert detect_mexf_format(document) == "yaml-v1"
    parsed = parse_mexf(document)
    assert parsed.source_format == "yaml-v1"
    assert parsed.metadata["name"] == "Instalador Ñandú"
    assert parsed.data["commands"][0]["args"] == ["--añadir"]


@pytest.mark.parametrize("encoding", ["utf-16", "utf-16-be", "utf-16-le-sin-bom"])
def test_legacy_json_document_is_read_in_utf16(tmp_path, encoding):
    document = _write(tmp_path, "legacy.mexf", json.dumps(LEGACY_JSON), encoding)

    assert detect_mexf_format(document) == "legacy-json"
    parsed = parse_mexf(document)
    assert parsed.source_format == "legacy-json"
    assert parsed.data["metadata"]["name"] == "Legacy Ñandú"


@pytest.mark.parametrize("encoding", ["utf-16", "utf-8-bom"])
def test_installer_preview_shows_the_metadata_in_utf16(tmp_path, encoding):
    document = _write(tmp_path, "demo.mexf", MAIN_MEXF, encoding)

    assert packagemaker._mexf_preview_metadata(document) == {
        "name": "Instalador Ñandú",
        "version": "v1.0",
        "description": "N/A",
    }


@pytest.mark.parametrize("encoding", ["utf-16", "utf-8-bom"])
def test_shell_plan_is_built_from_a_utf16_document(tmp_path, encoding):
    from lib.mexf_shell import load_shell_plan

    text = MAIN_MEXF + """file_associations:
  - extension: .iflapp
    prog_id: InfluentPackage
    description: Paquete Ñandú
    open_command: demo --open "%1"
"""
    document = _write(tmp_path, "main.mexf", text, encoding)

    assert load_shell_plan(document).associations[0].description == "Paquete Ñandú"


@pytest.mark.parametrize("encoding", ["utf-16", "utf-8-bom"])
def test_mexf_project_compiles_from_utf16_modules(tmp_path, encoding):
    from lib.blindcubeEngine.asksome_format import extract_asksome
    from lib.mexf_compiler import compile_mexf_project

    root = tmp_path / "proj"
    (root / ".mexf").mkdir(parents=True)
    (root / "details.xml").write_text(DETAILS_XML, encoding="utf-8")
    _write(root / ".mexf", "main.mexf", MAIN_MEXF, encoding)

    result = compile_mexf_project(root, tmp_path / "out.asksome")

    assert result.output.is_file()
    unpacked = tmp_path / "unpacked"
    extract_asksome(result.output, unpacked)
    merged = json.loads((unpacked / "main.mexf").read_text(encoding="utf-8"))
    assert merged["metadata"]["name"] == "Instalador Ñandú"


@pytest.mark.parametrize("encoding", ["utf-16", "utf-8-bom"])
def test_mexf_editor_loads_the_document_in_utf16(tmp_path, encoding):
    pytest.importorskip("PyQt6")
    from lib.mexf_editor_dialog import read_mexf_source

    document = _write(tmp_path, "main.mexf", MAIN_MEXF, encoding)

    assert read_mexf_source(str(document)) == MAIN_MEXF


def test_truly_binary_document_still_reports_an_unknown_format(tmp_path):
    document = tmp_path / "binary.mexf"
    document.write_bytes(b"\x00\x01\x02\x03binary\x00")

    assert detect_mexf_format(document) == "unknown"
    with pytest.raises(MexfError) as excinfo:
        parse_mexf(document)
    assert "desconocido" in str(excinfo.value)
