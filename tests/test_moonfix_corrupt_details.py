# -*- coding: utf-8 -*-
"""R-2f8c6d14: MoonFix repara un ``details.xml`` ilegible en carpeta canónica.

``moonfix --project`` sólo consultaba el nombre canónico de la carpeta cuando
``details.xml`` **no existía**. Con el archivo presente pero truncado (corte de
energía, disco lleno, edición a medias) el ``ParseError`` se avisaba y la
identidad quedaba vacía, así que el CLI abortaba con «falta details.xml y la
carpeta no sigue la ley de nombres» aunque la carpeta fuese canónica y el
archivo fuese justo el que la reparación reconstruye.
"""

import io
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from pathlib import Path

from lib.cliHandler import handle_cli_action
from lib.makeselfEngine.templates import create_project_from_templates

TRUNCATED = "<app><publisher>Acme</publisher><app>demo"


def _project(root: Path, folder: str, platform: str = "Danenone") -> Path:
    project = root / folder
    create_project_from_templates(
        project,
        "Acme",
        "demo",
        "Demo",
        "Tester",
        platform,
        version_base="1.0",
        timestamp="26.12-16.00",
    )
    return project


def _repair(project: Path, **identity) -> str:
    payload = {"path": str(project.parent), "project": str(project)}
    payload.update(identity)
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        handle_cli_action("repair_project", payload, None, headless=True)
    return buffer.getvalue()


class MoonFixCorruptDetailsTests(unittest.TestCase):
    def test_truncated_details_in_canonical_folder_is_rebuilt(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _project(Path(tmp), "Acme.demo.v1.0-26.12-16.00-AlphaCube", "AlphaCube")
            (project / "details.xml").write_text(TRUNCATED, encoding="utf-8")

            _repair(project)

            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("publisher"), "Acme")
            self.assertEqual(root.findtext("app"), "demo")
            self.assertEqual(root.findtext("platform"), "AlphaCube")
            self.assertIn("v1.0-26.12-16.00", root.findtext("version"))

    def test_valid_details_without_identity_is_completed_from_the_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _project(Path(tmp), "Acme.demo.v1.0-26.12-16.00-Danenone")
            (project / "details.xml").write_text("<app></app>", encoding="utf-8")

            _repair(project)

            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("publisher"), "Acme")
            self.assertEqual(root.findtext("app"), "demo")
            self.assertEqual(root.findtext("platform"), "Danenone")
            # El nombre visible no es el nombre completo de la carpeta.
            self.assertEqual(root.findtext("name"), "demo")

    def test_legacy_platform_tags_still_win_over_the_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _project(Path(tmp), "Acme.demo.v1.0-26.12-16.00-AlphaCube", "AlphaCube")
            (project / "details.xml").write_text(
                "<app><publisher>Acme</publisher><app>demo</app>"
                "<name>Demo</name><with>linux</with></app>",
                encoding="utf-8",
            )

            _repair(project)

            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("platform"), "Danenone")

    def test_corrupt_details_in_non_canonical_folder_still_reports_the_problem(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _project(Path(tmp), "carpeta-danada")
            (project / "details.xml").write_text(TRUNCATED, encoding="utf-8")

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

    def test_identity_flags_repair_corrupt_details_in_non_canonical_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _project(Path(tmp), "carpeta-danada")
            (project / "details.xml").write_text(TRUNCATED, encoding="utf-8")

            _repair(project, shortname="demo", publisher="Acme", version="1.0")

            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("publisher"), "Acme")
            self.assertEqual(root.findtext("app"), "demo")

    def test_readable_details_keeps_its_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _project(Path(tmp), "Acme.demo.v1.0-26.12-16.00-Danenone")
            (project / "details.xml").write_text(
                "<app><publisher>Acme</publisher><app>demo</app>"
                "<name>Nombre Propio</name><author>Otra Persona</author>"
                "<description>Descripción del autor</description>"
                "<platform>Danenone</platform><version>v1.0-26.12-16.00</version></app>",
                encoding="utf-8",
            )

            _repair(project)

            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("name"), "Nombre Propio")
            self.assertEqual(root.findtext("author"), "Otra Persona")
            self.assertEqual(root.findtext("description"), "Descripción del autor")


if __name__ == "__main__":
    unittest.main()
