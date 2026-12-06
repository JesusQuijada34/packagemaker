# -*- coding: utf-8 -*-
"""La compilación acepta los alias históricos de plataforma en ``details.xml``.

La ley de nombres sólo admite ``Danenone``, ``Knosthalij`` y ``AlphaCube``, pero
los proyectos creados por versiones anteriores pueden declarar ``Windows``,
``Linux`` o ``Multi``. ``FlangCompiler`` comparaba el valor crudo y
``should_compile_for_platform()`` devolvía ``False`` para cualquier alias, así
que el proyecto no se compilaba ni en su propia plataforma.
"""

import tempfile
import unittest
from pathlib import Path

from lib.blindcubeEngine.BuildThread import FlangCompiler

DETAILS = """<?xml version="1.0" encoding="UTF-8"?>
<app>
  <publisher>Acme</publisher>
  <app>demo</app>
  <name>Demo</name>
  <version>v1.0-26.01-10.00</version>
  <platform>{platform}</platform>
  <author>Acme</author>
</app>
"""


def _project(base: Path, platform: str) -> Path:
    project = base / "project"
    project.mkdir()
    (project / "details.xml").write_text(
        DETAILS.format(platform=platform), encoding="utf-8"
    )
    (project / "demo.py").write_text('print("demo")\n', encoding="utf-8")
    return project


def _compiler(project: Path) -> FlangCompiler:
    return FlangCompiler(project, output_path=project / "out", sandbox=False)


class PlatformAliasTests(unittest.TestCase):
    def test_alias_platform_is_normalized_after_parse(self):
        aliases = {
            "Windows": "Knosthalij",
            "Linux": "Danenone",
            "Multi": "AlphaCube",
            "windows": "Knosthalij",
            "all": "AlphaCube",
        }
        for raw, canonical in aliases.items():
            with self.subTest(raw=raw):
                with tempfile.TemporaryDirectory() as tmp:
                    compiler = _compiler(_project(Path(tmp), raw))
                    self.assertTrue(compiler.parse_details_xml())
                    self.assertEqual(compiler.platform_type, canonical)

    def test_alias_project_passes_the_platform_gate(self):
        cases = (
            ("Windows", "Windows"),
            ("Linux", "Linux"),
            ("Multi", "Windows"),
            ("Multi", "Linux"),
        )
        for raw, target in cases:
            with self.subTest(raw=raw, target=target):
                with tempfile.TemporaryDirectory() as tmp:
                    compiler = _compiler(_project(Path(tmp), raw))
                    self.assertTrue(compiler.parse_details_xml())
                    self.assertTrue(compiler.should_compile_for_platform(target))

    def test_unknown_platform_stays_visible_for_the_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            compiler = _compiler(_project(Path(tmp), "StoneCube"))
            self.assertTrue(compiler.parse_details_xml())
            self.assertEqual(compiler.platform_type, "StoneCube")
            self.assertFalse(compiler.should_compile_for_platform("Windows"))


if __name__ == "__main__":
    unittest.main()
