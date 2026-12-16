# -*- coding: utf-8 -*-
"""R-5b3e8d21: ``moonfix --project`` repara sin repetir la identidad.

El handler ya derivaba publisher, app, versión y plataforma del nombre canónico
de la carpeta y, como respaldo, de los argumentos. Pero el subparser marcaba
``--name`` y ``--shortname`` como obligatorios, así que la vía documentada
—«repara esta carpeta»— moría en argparse con código 2 antes de llegar al
handler, y obligaba a recordar unos datos que el proyecto dañado quizá ya no
tenía.
"""

import io
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from pathlib import Path

from lib.cliHandler import CLIHandler, handle_cli_action
from lib.makeselfEngine.templates import create_project_from_templates


def _damaged_project(root: Path, *, drop_details: bool = True) -> Path:
    project = root / "Acme.demo.v1.2-26.12-16.00-Danenone"
    create_project_from_templates(
        project,
        "Acme",
        "demo",
        "Demo",
        "Tester",
        "Danenone",
        version_base="1.2",
        timestamp="26.12-16.00",
    )
    if drop_details:
        (project / "details.xml").unlink()
    (project / "config" / "settings.json").write_text("{broken", encoding="utf-8")
    return project


class MoonFixProjectOnlyParserTests(unittest.TestCase):
    def test_parser_accepts_a_project_path_without_identity_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            handler = CLIHandler(base_dir=tmp)
            args = handler.parser.parse_args(
                ["moonfix", "--project", str(Path(tmp) / "project"), "--headless"]
            )
            action, data, options = handler.get_action(args)

            self.assertEqual(action, "repair_project")
            self.assertEqual(data["project"], str(Path(tmp) / "project"))
            self.assertIsNone(data["name"])
            self.assertIsNone(data["shortname"])
            self.assertTrue(options["headless"])

    def test_parser_still_accepts_the_identity_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            handler = CLIHandler(base_dir=tmp)
            args = handler.parser.parse_args(
                ["moonfix", "--name", "Demo", "--shortname", "demo", "--headless"]
            )
            _action, data, _options = handler.get_action(args)

            self.assertEqual(data["name"], "Demo")
            self.assertEqual(data["shortname"], "demo")


class MoonFixProjectOnlyRepairTests(unittest.TestCase):
    def test_project_path_alone_repairs_identity_from_the_folder_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _damaged_project(Path(tmp))

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                handle_cli_action(
                    "repair_project",
                    {"path": str(project.parent), "project": str(project)},
                    None,
                    headless=True,
                )

            self.assertIn("MoonFix", buffer.getvalue())
            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("publisher"), "Acme")
            self.assertEqual(root.findtext("app"), "demo")
            self.assertEqual(root.findtext("platform"), "Danenone")
            self.assertEqual(root.findtext("version"), "v1.2-26.12-16.00")
            settings = json.loads(
                (project / "config" / "settings.json").read_text(encoding="utf-8")
            )
            self.assertEqual(settings["publisher"], "Acme")

    def test_missing_path_and_identity_reports_a_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                with self.assertRaises(SystemExit) as ctx:
                    handle_cli_action(
                        "repair_project", {"path": tmp}, None, headless=True
                    )

            self.assertEqual(ctx.exception.code, 1)
            self.assertIn("MoonFix necesita saber qué reparar", buffer.getvalue())

    def test_shortname_alone_still_locates_the_project_in_the_base_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            # ``locate_project`` lista carpetas con ``details.xml``; aquí se
            # comprueba el flujo clásico (proyecto localizable) sin ``--project``.
            project = _damaged_project(Path(tmp), drop_details=False)

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                handle_cli_action(
                    "repair_project",
                    {"path": tmp, "shortname": "demo", "publisher": "Acme", "version": "1.2"},
                    None,
                    headless=True,
                )

            self.assertIn("MoonFix", buffer.getvalue())
            settings = json.loads(
                (project / "config" / "settings.json").read_text(encoding="utf-8")
            )
            self.assertEqual(settings["publisher"], "Acme")


if __name__ == "__main__":
    unittest.main()
