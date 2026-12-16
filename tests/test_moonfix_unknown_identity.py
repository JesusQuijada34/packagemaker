# -*- coding: utf-8 -*-
"""R-7c3e5a82: MoonFix no revienta si no puede deducir la identidad.

``moonfix --project`` acepta una carpeta dañada sin ``details.xml`` y toma la
identidad del nombre canónico. Con una carpeta que no sigue la ley de nombres
no hay de dónde sacarla, y el handler pasaba ``None`` a la plantilla: el CLI
terminaba con ``AttributeError: 'NoneType' object has no attribute 'strip'`` en
``build_variables()`` en vez de explicar qué falta.
"""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import xml.etree.ElementTree as ET

from lib.cliHandler import handle_cli_action
from lib.makeselfEngine.templates import create_project_from_templates


def _damaged_project(root: Path, folder: str) -> Path:
    project = root / folder
    create_project_from_templates(
        project,
        "Acme",
        "demo",
        "Demo",
        "Tester",
        "Danenone",
        version_base="1.0",
        timestamp="26.12-16.00",
    )
    (project / "details.xml").unlink()
    return project


def _repair(project: Path, **identity):
    payload = {"path": str(project.parent), "project": str(project)}
    payload.update(identity)
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        handle_cli_action("repair_project", payload, None, headless=True)
    return buffer.getvalue()


class MoonFixUnknownIdentityTests(unittest.TestCase):
    def test_non_canonical_folder_without_identity_reports_a_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _damaged_project(Path(tmp), "carpeta-danada")

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                with self.assertRaises(SystemExit) as ctx:
                    handle_cli_action(
                        "repair_project",
                        {"path": str(project.parent), "project": str(project)},
                        None,
                        headless=True,
                    )

            self.assertEqual(ctx.exception.code, 1)
            output = buffer.getvalue()
            self.assertIn("No se pudo deducir la identidad", output)
            self.assertNotIn("Traceback", output)
            self.assertFalse((project / "details.xml").exists())

    def test_identity_flags_repair_a_non_canonical_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _damaged_project(Path(tmp), "carpeta-danada")

            _repair(project, shortname="demo", publisher="Acme", version="1.0")

            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("publisher"), "Acme")
            self.assertEqual(root.findtext("app"), "demo")

    def test_canonical_folder_still_repairs_without_identity_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _damaged_project(
                Path(tmp), "Acme.demo.v1.0-26.12-16.00-Danenone"
            )

            _repair(project)

            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("publisher"), "Acme")
            self.assertEqual(root.findtext("app"), "demo")
            self.assertEqual(root.findtext("platform"), "Danenone")


if __name__ == "__main__":
    unittest.main()
