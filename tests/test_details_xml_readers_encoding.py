# -*- coding: utf-8 -*-
"""Los lectores de ``details.xml`` entienden «UTF-8 con BOM» y UTF-16.

``details.xml`` lo puede editar el usuario con cualquier editor: el Bloc de
notas lo guarda como «UTF-8 con BOM» o como «Unicode» (UTF-16) y la plantilla
mantiene la declaración ``encoding="utf-8"``. ``ET.parse`` resuelve la
codificación por los bytes, así que el analizador abortaba con «encoding
specified in the XML declaration is incorrect»: el build se detenía con ese
error, el IDE, el dashboard y la TUI mostraban «Unknown», MoonFix lo marcaba
como XML corrupto y el actualizador no leía la versión. Todos los lectores de
un proyecto usan ahora ``lib.file_ops.read_xml_tolerant``.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ENCODINGS = ("utf-16", "utf-8-sig")

DETAILS = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    "<app>"
    "<publisher>Influent</publisher>"
    "<app>demo</app>"
    "<name>Demostración</name>"
    "<version>v1.0.0</version>"
    "<platform>Danenone</platform>"
    "<author>Ñandú</author>"
    "</app>"
)


def _write_details(path: Path, encoding: str) -> None:
    if encoding == "utf-16":
        path.write_bytes(DETAILS.encode("utf-16"))
    else:
        path.write_bytes(b"\xef\xbb\xbf" + DETAILS.encode("utf-8"))


def _project(root: Path) -> Path:
    project = root / "Influent.demo.v1.0.0-26.01-12.00-Danenone"
    project.mkdir()
    (project / "app").mkdir()
    (project / "config").mkdir()
    return project


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_tolerant_reader_decodes_the_metadata(tmp_path, encoding):
    from lib.file_ops import read_xml_tolerant

    details = tmp_path / "details.xml"
    _write_details(details, encoding)

    root = read_xml_tolerant(details)

    assert root.findtext("name") == "Demostración"
    assert root.findtext("author") == "Ñandú"


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_project_locator_reads_the_metadata(tmp_path, encoding):
    from lib.project_locator import read_metadata

    details = tmp_path / "details.xml"
    _write_details(details, encoding)

    data = read_metadata(details)

    assert data["publisher"] == "Influent"
    assert data["app"] == "demo"
    assert data["version"] == "v1.0.0"


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_project_ide_reads_the_metadata(tmp_path, encoding):
    from lib.iflapp_ide import read_details

    project = _project(tmp_path)
    _write_details(project / "details.xml", encoding)

    data = read_details(project)

    assert data["name"] == "Demostración"
    assert data["author"] == "Ñandú"
    assert data["platform"] == "Danenone"


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_build_parses_the_metadata(tmp_path, encoding):
    from lib.blindcubeEngine.BuildThread import FlangCompiler

    project = _project(tmp_path)
    _write_details(project / "details.xml", encoding)

    compiler = FlangCompiler(project, tmp_path / "out")

    assert compiler.parse_details_xml() is True
    assert compiler.metadata["publisher"] == "Influent"
    assert compiler.metadata["author"] == "Ñandú"


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_build_copies_the_details_with_the_target_platform(tmp_path, encoding):
    from lib.blindcubeEngine.BuildThread import FlangCompiler

    project = _project(tmp_path)
    _write_details(project / "details.xml", encoding)
    compiler = FlangCompiler(project, tmp_path / "out")
    package = tmp_path / "package"
    package.mkdir()

    compiler._update_and_copy_details_xml(package, "Knosthalij")

    raw = (package / "details.xml").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    root = ET.fromstring(raw.decode("utf-8"))
    assert root.findtext("platform") == "Knosthalij"
    assert root.findtext("name") == "Demostración"


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_mexf_compiler_reads_the_metadata(tmp_path, encoding):
    from lib.mexf_compiler import read_project_details

    project = _project(tmp_path)
    _write_details(project / "details.xml", encoding)

    details = read_project_details(project)

    assert details["publisher"] == "Influent"
    assert details["author"] == "Ñandú"


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_project_diagnostics_does_not_report_a_corrupt_xml(tmp_path, encoding):
    from lib.project_diagnostics import check_project_issues

    project = _project(tmp_path)
    _write_details(project / "details.xml", encoding)

    issues = {issue["type"] for issue in check_project_issues(str(project))}

    assert "corrupt_xml" not in issues


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_updater_reads_the_version(tmp_path, encoding):
    from lib.coreUpdater.core import _rXml

    details = tmp_path / "details.xml"
    _write_details(details, encoding)

    assert _rXml(str(details))["version"] == "v1.0.0"


def test_corrupt_details_still_read_as_unreadable(tmp_path):
    from lib.iflapp_ide import read_details
    from lib.project_diagnostics import check_project_issues
    from lib.project_locator import read_metadata

    project = _project(tmp_path)
    (project / "details.xml").write_bytes(b"<app><publisher>")

    assert read_metadata(project / "details.xml") == {}
    assert read_details(project) == {}
    assert "corrupt_xml" in {
        issue["type"] for issue in check_project_issues(str(project))
    }
