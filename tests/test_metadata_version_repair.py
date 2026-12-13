# -*- coding: utf-8 -*-
"""Un ``details.xml`` con ``<version>1</version>`` también se puede compilar.

La creación y el formulario de compilación aceptan ``1`` y ``v2`` porque
``normalize_version_base`` completa el componente menor, y ``validate_build_fields``
lo declara válido a propósito. Pero ``parse_details_xml`` guardaba la versión
cruda: el nombre canónico exige ``X.x`` y el build abortaba con «Versión
inválida» sin producir paquete. La versión se repara en la frontera de los
metadatos, sin tocar una ya canónica (que conserva su marca temporal).
"""

import sys
import tempfile
import unittest
from pathlib import Path

from lib.blindcubeEngine.BuildThread import FlangCompiler
from lib.projectNameFormatter import ProjectNameFormatter

TARGET = "Windows" if sys.platform.startswith("win") else "Linux"


def _make_project(root: Path, version: str) -> Path:
    project = root / "project"
    project.mkdir()
    (project / "details.xml").write_text(
        "<app><publisher>Influent</publisher><app>portableapp</app>"
        f"<name>Portable</name><version>{version}</version>"
        "<platform>AlphaCube</platform><author>QA</author></app>",
        encoding="utf-8",
    )
    (project / "portableapp.py").write_text("print('portable')\n", encoding="utf-8")
    return project


class MetadataVersionRepairTests(unittest.TestCase):
    def _parsed_version(self, version: str) -> str:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            compiler = FlangCompiler(
                _make_project(root, version),
                root / "output",
                compiler_name="zipapp",
                sandbox=False,
            )
            self.assertTrue(compiler.parse_details_xml(), compiler.last_error)
            return compiler.metadata["version"]

    def test_short_versions_are_completed(self):
        self.assertEqual(self._parsed_version("1"), "1.0")
        self.assertEqual(self._parsed_version("v2"), "2.0")

    def test_canonical_version_keeps_its_timestamp(self):
        self.assertEqual(
            self._parsed_version("v1.0-26.12-02.03"), "v1.0-26.12-02.03"
        )

    def test_version_without_numbers_falls_back_like_creation(self):
        self.assertEqual(self._parsed_version("abc"), "1.0")

    def test_naming_accepts_the_repaired_version(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            compiler = FlangCompiler(
                _make_project(root, "1"),
                root / "output",
                compiler_name="zipapp",
                sandbox=False,
            )
            self.assertTrue(compiler.parse_details_xml(), compiler.last_error)
            self.assertTrue(
                compiler._validate_metadata_naming(), compiler.last_error
            )

    def test_build_with_short_version_produces_a_canonical_package(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            output = root / "output"
            compiler = FlangCompiler(
                _make_project(root, "1"),
                output,
                compiler_name="zipapp",
                sandbox=False,
            )

            self.assertTrue(compiler.parse_details_xml(), compiler.last_error)
            self.assertTrue(compiler.find_scripts(), compiler.last_error)
            self.assertTrue(compiler.compile_binaries(TARGET), compiler.last_error)
            self.assertTrue(compiler.create_package(TARGET), compiler.last_error)

            package_dir = next(path for path in output.iterdir() if path.is_dir())
            parsed = ProjectNameFormatter.parse_project_folder(package_dir.name)
            self.assertIsNotNone(parsed, package_dir.name)
            self.assertEqual(parsed["publisher"], "Influent")
            self.assertEqual(parsed["app"], "portableapp")
            self.assertEqual(parsed["version"], "1.0")


if __name__ == "__main__":
    unittest.main()
