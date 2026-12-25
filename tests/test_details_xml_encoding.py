# -*- coding: utf-8 -*-
"""R-4b8e1d37: un ``details.xml`` con BOM o en UTF-16 rompía la reparación.

Un archivo que el usuario abre con el Bloc de notas y guarda como «UTF-8 con
BOM» o «Unicode» (UTF-16) conserva la declaración ``encoding="utf-8"`` de la
plantilla, así que ``ET.parse(path)`` aborta con «encoding specified in the XML
declaration is incorrect». En ``repair_project_from_templates`` la comparación
se hacía además con ``read_text(encoding="utf-8")``, que lanza
``UnicodeDecodeError`` —no es ``OSError``— y escapaba del ``except``: MoonFix
moría justo en el archivo que la reparación reconstruye, después de haber
creado carpetas. La TUI, por su parte, mostraba el error del códec en lugar del
contenido.
"""

import io
import tempfile
import xml.etree.ElementTree as ET
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from lib import tui
from lib.cliHandler import handle_cli_action
from lib.makeselfEngine.templates import (
    create_project_from_templates,
    repair_project_from_templates,
)

IDENTITY = {
    "publisher": "Acme",
    "app": "demo",
    "name": "Demo",
    "author": "Tester",
}

CUSTOM_TAG = "  <homepage>https://acme.example</homepage>\n"


def _project(root: Path, platform: str = "Danenone", timestamp: str = "26.12-16.00") -> Path:
    project = root / f"Acme.demo.v1.0-{timestamp}-{platform}"
    create_project_from_templates(
        project,
        IDENTITY["publisher"],
        IDENTITY["app"],
        IDENTITY["name"],
        IDENTITY["author"],
        platform,
        description="Descripcion del autor",
        version_base="1.0",
        timestamp=timestamp,
    )
    return project


def _reencode_details(project: Path, encoding: str) -> Path:
    details = project / "details.xml"
    text = details.read_text(encoding="utf-8").replace("</app>", CUSTOM_TAG + "</app>")
    details.write_text(text, encoding=encoding)
    return details


def _repair(project: Path) -> dict:
    return repair_project_from_templates(
        project,
        IDENTITY["publisher"],
        IDENTITY["app"],
        IDENTITY["name"],
        IDENTITY["author"],
        "Danenone",
        version_base="1.0",
    )


def test_repair_rebuilds_a_utf16_details_xml_as_utf8(tmp_path):
    project = _project(tmp_path)
    details = _reencode_details(project, "utf-16")
    assert details.read_bytes().startswith(b"\xff\xfe")

    result = _repair(project)

    raw = details.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert raw.decode("utf-8").startswith("<?xml")
    assert "details.xml" in result["files"]


def test_repair_keeps_metadata_written_by_the_author(tmp_path):
    project = _project(tmp_path)
    _reencode_details(project, "utf-16")

    _repair(project)

    root = ET.fromstring((project / "details.xml").read_text(encoding="utf-8"))
    assert root.findtext("description") == "Descripcion del autor"
    assert root.findtext("year") == "2026"
    assert root.findtext("homepage") == "https://acme.example"
    assert root.findtext("version") == "v1.0-26.12-16.00"


def test_repair_normalizes_a_utf8_details_xml_with_bom(tmp_path):
    project = _project(tmp_path)
    details = _reencode_details(project, "utf-8-sig")

    result = _repair(project)

    assert not details.read_bytes().startswith(b"\xef\xbb\xbf")
    assert "details.xml" in result["files"]


def test_a_second_repair_does_not_touch_an_identical_details_xml(tmp_path):
    project = _project(tmp_path)
    _reencode_details(project, "utf-16")
    _repair(project)
    before = (project / "details.xml").stat().st_mtime_ns

    result = _repair(project)

    assert "details.xml" not in result["files"]
    assert (project / "details.xml").stat().st_mtime_ns == before


def test_crlf_details_xml_is_not_rewritten(tmp_path):
    project = _project(tmp_path)
    details = project / "details.xml"
    text = details.read_text(encoding="utf-8").replace("\n", "\r\n")
    details.write_bytes(text.encode("utf-8"))

    result = _repair(project)

    assert "details.xml" not in result["files"]
    assert b"\r\n" in details.read_bytes()


def test_tui_shows_a_utf16_details_xml_instead_of_the_codec_error(tmp_path):
    project = _project(tmp_path)
    _reencode_details(project, "utf-16")

    output = io.StringIO()
    with patch.object(tui, "_pause"), redirect_stdout(output):
        tui._show_details_xml(project)

    printed = output.getvalue()
    assert "codec can't decode" not in printed
    assert "<publisher>Acme</publisher>" in printed


def test_moonfix_cli_repairs_a_utf16_details_xml_without_warning(tmp_path):
    base = Path(tempfile.mkdtemp(dir=tmp_path))
    project = _project(base)
    details = _reencode_details(project, "utf-16")

    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        handle_cli_action(
            "repair_project",
            {"path": str(base), "project": str(project)},
            None,
            headless=True,
        )

    assert "details.xml" in out.getvalue()
    assert err.getvalue().strip() == ""
    root = ET.fromstring(details.read_text(encoding="utf-8"))
    assert root.findtext("description") == "Descripcion del autor"
    assert root.findtext("homepage") == "https://acme.example"
