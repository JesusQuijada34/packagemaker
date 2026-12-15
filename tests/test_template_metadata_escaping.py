# -*- coding: utf-8 -*-
"""Metadatos del proyecto con caracteres especiales (R-6c9e2a84).

Las plantillas sustituían los valores tal cual. Un nombre o un autor con ``&``,
``<`` o comillas dejaba el proyecto sin ``details.xml`` (el XML no era válido y
``save_pretty_xml_from_string`` se limitaba a imprimir el error), rompía
``config/settings.json`` (JSON inválido) y desbalanceaba las cadenas de
``version.res``. El proyecto se informaba como creado y el build fallaba
después con un error confuso.
"""

import json
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lib import projectFactory
from lib.makeselfEngine import templates
from lib.makeselfEngine.templates import (
    create_project_from_templates,
    repair_project_from_templates,
)

TIMESTAMP = "26.12-10.00"
NAME = 'Rock & Roll "X" <Y>'
AUTHOR = 'Smith & Sons "A" <B>'
DESCRIPTION = "Música & arte <en vivo>"


def _create(root: Path, **kwargs) -> Path:
    project = root / "Acme.Demo.v1.0-26.12-10.00-Danenone"
    create_project_from_templates(
        project,
        "Acme",
        "demo",
        kwargs.pop("name", NAME),
        kwargs.pop("author", AUTHOR),
        "Danenone",
        version_base="1.0",
        description=kwargs.pop("description", DESCRIPTION),
        timestamp=TIMESTAMP,
        **kwargs,
    )
    return project


def _rc_value(text: str, key: str) -> str:
    """Valor de una línea ``VALUE "clave", "texto"`` con los escapes de RC."""
    match = re.search(rf'VALUE "{key}", "(.*)"$', text, re.MULTILINE)
    if match is None:
        raise AssertionError(f"Sin entrada {key} en version.res")
    return match.group(1).replace('\\"', '"').replace("\\\\", "\\")


class TestDetailsXmlEscaping(unittest.TestCase):
    def test_special_characters_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp))

            details = project / "details.xml"
            self.assertTrue(details.is_file(), "details.xml no se escribió")
            root = ET.parse(details).getroot()
            self.assertEqual(root.findtext("name"), NAME)
            self.assertEqual(root.findtext("author"), AUTHOR)
            self.assertEqual(root.findtext("description"), DESCRIPTION)
            self.assertEqual(root.findtext("publisher"), "Acme")

    def test_ampersand_in_plain_name_is_escaped(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp), name="Rock & Roll", author="A & B")
            raw = (project / "details.xml").read_text(encoding="utf-8")
            self.assertIn("Rock &amp; Roll", raw)
            self.assertNotIn("Rock & Roll", raw)

    def test_repair_keeps_escaped_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp))
            (project / "details.xml").unlink()

            repair_project_from_templates(
                project, "Acme", "demo", NAME, AUTHOR, "Danenone", version_base="1.0"
            )

            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("name"), NAME)
            self.assertEqual(root.findtext("author"), AUTHOR)

    def test_create_fails_loudly_when_details_cannot_be_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(
                templates, "save_pretty_xml_from_string", return_value=False
            ):
                with self.assertRaises(OSError):
                    _create(Path(tmp))


class TestSettingsJsonEscaping(unittest.TestCase):
    def test_quotes_and_backslashes_keep_valid_json(self):
        author = 'Ana "La Jefa" \\ Cía'
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp), author=author)

            data = json.loads((project / "config" / "settings.json").read_text("utf-8"))
            self.assertEqual(data["author"], author)
            self.assertEqual(data["publisher"], "Acme")
            self.assertEqual(data["app"], "demo")


class TestVersionResEscaping(unittest.TestCase):
    def test_quoted_strings_are_escaped(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp))
            text = (project / "version.res").read_text(encoding="utf-8")

            self.assertEqual(_rc_value(text, "FileDescription"), f"Acme {NAME} by {AUTHOR}")
            self.assertIn(NAME, _rc_value(text, "ProductName"))
            self.assertIn(AUTHOR, _rc_value(text, "FileVersion"))
            for line in text.splitlines():
                match = re.match(r'^\s*VALUE "[^"]*", "(.*)"$', line)
                if match is None:
                    continue
                body = match.group(1)
                # Cada comilla interior va escapada: sólo quedan las dos que
                # delimitan la cadena.
                self.assertEqual(body.count('"') - body.count('\\"'), 0, line)

    def test_project_factory_version_res_escapes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = projectFactory.create_version_res(
                tmp, "Acme", NAME, "demo", "1.0", AUTHOR
            )
            text = Path(out).read_text(encoding="utf-8")
            self.assertIn('\\"X\\"', text)
            self.assertEqual(_rc_value(text, "FileDescription"), f"Acme {NAME} by {AUTHOR}")


if __name__ == "__main__":
    unittest.main()
