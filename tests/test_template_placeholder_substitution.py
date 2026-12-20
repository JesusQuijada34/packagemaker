# -*- coding: utf-8 -*-
"""R-7a4d2c96: los metadatos no deben reinterpretarse como marcadores.

``_safe_substitute`` sustituía clave por clave, así que un valor insertado que
contenía otro marcador se volvía a procesar. Un proyecto llamado
«Demo __AUTHOR__», con autor «Tester», se creaba como «Demo Tester» en
``details.xml``, el README y ``version.res``. Los marcadores desconocidos deben
conservarse tal cual y los reales deben seguir sustituyéndose.
"""

import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from lib.makeselfEngine.templates import (
    _safe_substitute,
    create_project_from_templates,
)

TIMESTAMP = "26.12-10.00"


def _create(root: Path, **kwargs) -> Path:
    project = root / "Acme.demo.v1.0-26.12-10.00-Danenone"
    create_project_from_templates(
        project,
        "Acme",
        "demo",
        kwargs.pop("name", "Demo"),
        kwargs.pop("author", "Tester"),
        "Danenone",
        version_base="1.0",
        description=kwargs.pop("description", ""),
        timestamp=TIMESTAMP,
        **kwargs,
    )
    return project


class SafeSubstituteTests(unittest.TestCase):
    def test_inserted_value_is_not_rescanned(self):
        result = _safe_substitute(
            "name=__NAME__ author=__AUTHOR__",
            {"NAME": "__AUTHOR__", "AUTHOR": "Tester"},
        )
        self.assertEqual(result, "name=__AUTHOR__ author=Tester")

    def test_unknown_placeholder_is_preserved(self):
        self.assertEqual(
            _safe_substitute("__NAME__ __MISSING__", {"NAME": "Demo"}),
            "Demo __MISSING__",
        )

    def test_repeated_placeholder_is_replaced_everywhere(self):
        self.assertEqual(
            _safe_substitute("__NAME__/__NAME__", {"NAME": "Demo"}),
            "Demo/Demo",
        )


class MetadataWithPlaceholderTests(unittest.TestCase):
    def test_name_with_placeholder_stays_literal_in_details_and_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp), name="Demo __AUTHOR__")
            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("name"), "Demo __AUTHOR__")
            self.assertEqual(root.findtext("author"), "Tester")
            readme = (project / "README.md").read_text(encoding="utf-8")
            self.assertIn("# Demo __AUTHOR__", readme)

    def test_description_with_placeholder_stays_literal(self):
        with tempfile.TemporaryDirectory() as tmp:
            description = "Usa __VERSION__ como marcador"
            project = _create(Path(tmp), description=description)
            root = ET.parse(project / "details.xml").getroot()
            self.assertEqual(root.findtext("description"), description)

    def test_real_markers_still_resolve(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = _create(Path(tmp))
            marker = (project / "app" / ".app-container").read_text(
                encoding="utf-8"
            )
            self.assertIn("app/.", marker)
            self.assertNotIn("__FOLDER__", marker)
            self.assertNotIn("__HASH__", marker)


if __name__ == "__main__":
    unittest.main()
