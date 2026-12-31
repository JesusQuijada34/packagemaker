# -*- coding: utf-8 -*-
"""R-7d5a2c18: el build headless también genera el ``.asksome`` del ``.mexf``.

``FlangCompiler.run()`` —el camino de la ventana y de la TUI— llamaba al paso
``.mexf`` antes de compilar el ``.iflapp``, pero las dos ramas headless del CLI
(``compile_project`` y ``buildthis``) reproducen los pasos a mano y se saltaban
justo ese, así que un build de CI nunca producía el artefacto que instala
``--install-asksome``. Ahora las tres vías usan
``FlangCompiler.compile_mexf_artifacts()``.
"""
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.cliHandler import handle_cli_action  # noqa: E402

DETAILS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<app>
  <publisher>Acme</publisher>
  <app>demo</app>
  <name>Demo</name>
  <version>v1.0-26.12-16.00</version>
  <author>Tester</author>
  <platform>Danenone</platform>
</app>
"""

MAIN_MEXF = """format: mexf
version: 1
metadata:
  id: acme.demo
  name: Demo
  version: v1.0
runtime:
  launcher: argv
"""


def _make_project(base: Path) -> Path:
    project = base / "Acme.demo.v1.0-26.12-16.00-Danenone"
    project.mkdir(parents=True)
    (project / "details.xml").write_text(DETAILS_XML, encoding="utf-8")
    (project / "demo.py").write_text("print('hola')\n", encoding="utf-8")
    return project


class _RecordingCompiler:
    """Doble de ``FlangCompiler`` que registra el orden de los pasos del build."""

    instances = []

    def __init__(self, project_path, output_path, **kwargs):
        self.project_path = Path(project_path)
        self.output_path = Path(output_path)
        self.metadata = {
            "publisher": "Acme",
            "app": "demo",
            "version": "v1.0-26.12-16.00",
            "platform": "Danenone",
        }
        self.hardening_methods = []
        self.last_error = ""
        self.calls = []
        type(self).instances.append(self)

    def parse_details_xml(self):
        return True

    def find_scripts(self):
        return True

    def compile_mexf_artifacts(self):
        self.calls.append("mexf")
        return None

    def compile_binaries(self, platform):
        self.calls.append("binaries")
        return True

    def create_package(self, platform):
        self.calls.append("package")
        return True

    def compress_to_iflapp(self, package_path, iflapp_file):
        self.calls.append("iflapp")
        return True

    def verify_in_sandbox(self, iflapp_file):
        self.calls.append("verify")

    def _cleanup_package_folder(self, package_path, iflapp_file):
        pass

    def cleanup_processed_project(self, iflapp_file):
        pass


@pytest.mark.parametrize("action", ["buildthis", "compile_project"])
def test_headless_build_runs_the_mexf_step_before_the_binaries(tmp_path, action):
    project = _make_project(tmp_path / "projects")
    output = tmp_path / "out"
    data = {"path": str(project)}
    if action == "compile_project":
        data = {
            "path": str(project.parent),
            "name": "Demo",
            "shortname": "demo",
            "publisher": "Acme",
            "version": "1.0",
        }

    _RecordingCompiler.instances = []
    with patch(
        "lib.blindcubeEngine.BuildThread.FlangCompiler", _RecordingCompiler
    ), redirect_stdout(io.StringIO()):
        handle_cli_action(
            action, data, None, headless=True, output=str(output), sandbox=False
        )

    compiler = _RecordingCompiler.instances[0]
    assert compiler.calls[:2] == ["mexf", "binaries"]
    assert "iflapp" in compiler.calls


def test_mexf_artifact_step_is_optional_and_writes_the_artifact(tmp_path):
    from lib.blindcubeEngine.BuildThread import FlangCompiler

    plain = _make_project(tmp_path / "plain")
    output = tmp_path / "releases"
    plain_compiler = FlangCompiler(
        plain, output, log_callback=lambda _msg: None, sandbox=False
    )
    assert plain_compiler.compile_mexf_artifacts() is None
    assert plain_compiler.procedure == []
    assert not list(output.glob("*.asksome"))

    (plain / ".mexf").mkdir()
    (plain / ".mexf" / "main.mexf").write_text(MAIN_MEXF, encoding="utf-8")
    artifact = plain_compiler.compile_mexf_artifacts()

    assert artifact == output / "demo.asksome"
    assert artifact.is_file()
    assert any("asksome" in step.lower() for step in plain_compiler.procedure)
