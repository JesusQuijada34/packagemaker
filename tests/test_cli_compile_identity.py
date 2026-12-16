# -*- coding: utf-8 -*-
"""R-7d4c1e92: ``compile`` y ``moonfix`` localizan el proyecto sin inventarlo.

``--author`` tiene como valor por defecto ``Unknown`` en ``create``, donde sí es
el autor que se escribe en ``details.xml``. En ``compile`` y ``moonfix`` sólo
sirve de pista para localizar el proyecto, así que ese valor por defecto se
usaba como publisher y la búsqueda fallaba con «No se encontró proyecto que
coincida con Unknown.<app>». Además ``compile`` exigía ``--name``, que el
handler nunca usa: los metadatos salen del propio ``details.xml``.
"""

import io
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.cliHandler import CLIHandler, _identity_hints, handle_cli_action  # noqa: E402
from lib.makeselfEngine.template_engine import (  # noqa: E402
    create_project_from_templates,
    templates_available,
)

pytestmark = pytest.mark.skipif(
    not templates_available(),
    reason="sin plantillas de proyecto (bundle sin src/templates)",
)


def _project(root: Path) -> Path:
    project = root / "Acme.demo.v1.0-26.12-16.00-Danenone"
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
    return project


class CompileIdentityParserTests(unittest.TestCase):
    def test_compile_does_not_require_the_display_name(self):
        handler = CLIHandler(base_dir=str(ROOT))
        args = handler.parser.parse_args(["compile", "--shortname", "demo"])
        action, data, _options = handler.get_action(args)

        self.assertEqual(action, "compile_project")
        self.assertIsNone(data["name"])

    def test_compile_does_not_default_the_author(self):
        handler = CLIHandler(base_dir=str(ROOT))
        args = handler.parser.parse_args(["compile", "--shortname", "demo"])

        self.assertIsNone(handler.get_action(args)[1]["author"])


class IdentityHintTests(unittest.TestCase):
    def test_absent_author_is_not_a_publisher(self):
        self.assertEqual(_identity_hints({"shortname": "demo"}), (None, "demo"))

    def test_author_is_a_publisher_when_written(self):
        self.assertEqual(
            _identity_hints({"author": "Acme", "shortname": "demo"}), ("Acme", "demo")
        )

    def test_explicit_publisher_wins_over_the_author(self):
        hints = _identity_hints(
            {"publisher": "Acme", "author": "Tester", "shortname": "demo"}
        )

        self.assertEqual(hints, ("Acme", "demo"))

    def test_display_name_is_the_app_when_the_shortname_is_absent(self):
        self.assertEqual(_identity_hints({"name": "Demo Uno"}), (None, "demo-uno"))


class CompileWithoutIdentityTests(unittest.TestCase):
    def test_compile_finds_the_project_without_publisher_or_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            output = base / "out"

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                handle_cli_action(
                    "compile_project",
                    {
                        "path": str(base),
                        "shortname": "demo",
                        "name": None,
                        "author": None,
                        "publisher": None,
                        "version": "1.0",
                    },
                    None,
                    headless=True,
                    compiler="zipapp",
                    sandbox=False,
                    output=str(output),
                )

            packages = list(output.glob("Acme.demo.v1.0-*.iflapp"))
            self.assertEqual(len(packages), 1, buffer.getvalue())
            self.assertTrue(project.is_dir())


class MoonFixWithoutIdentityTests(unittest.TestCase):
    def test_moonfix_finds_the_project_without_publisher(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = _project(base)
            settings = project / "config" / "settings.json"
            settings.write_text("{broken", encoding="utf-8")

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                handle_cli_action(
                    "repair_project",
                    {
                        "path": str(base),
                        "shortname": "demo",
                        "name": None,
                        "author": None,
                        "publisher": None,
                    },
                    None,
                    headless=True,
                )

            self.assertEqual(
                json.loads(settings.read_text(encoding="utf-8")).get("app"), "demo"
            )
            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("publisher"), "Acme")


if __name__ == "__main__":
    unittest.main()
