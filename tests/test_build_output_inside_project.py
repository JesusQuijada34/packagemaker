# -*- coding: utf-8 -*-
"""El build conserva su salida cuando ``--output`` vive dentro del proyecto.

``dist`` y ``build`` son nombres que la limpieza trata como artefactos del
compilador. Si el usuario elige uno de ellos como carpeta de salida, el
``.iflapp`` recién creado está dentro de esa carpeta: borrarla al terminar
dejaba el build «con éxito» apuntando a una ruta inexistente (issue #133).
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from lib.blindcubeEngine.BuildThread import FlangCompiler
from lib.blindcubeEngine.iflapp_format import read_iflapp_header
from lib.makeselfEngine.template_engine import create_project_from_templates
from lib.projectNameFormatter import ProjectNameFormatter


class OutputInsideProjectTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _project(self):
        name = ProjectNameFormatter.format_project_folder(
            "Influent", "demo", "1.0", "Danenone"
        )
        project = self.root / name
        create_project_from_templates(
            project,
            publisher="Influent",
            app_id="demo",
            name="Demo",
            author="Tester",
            platform="Danenone",
            version_base="1.0",
        )
        return project

    def _build_inside(self, subfolder):
        project = self._project()
        output = project / subfolder
        compiler = FlangCompiler(
            project, output_path=output, sandbox=False, compiler_name="zipapp"
        )

        result = compiler.run()

        self.assertIsNotNone(result, compiler.last_error)
        self.assertTrue(result.is_file(), "el build no puede borrar su propio .iflapp")
        self.assertEqual(result.parent, output.resolve())
        self.assertTrue(output.is_dir())
        self.assertTrue((project / "details.xml").is_file())
        self.assertTrue((project / "app").is_dir())
        return output, result

    def test_dist_output_survives_cleanup(self):
        output, result = self._build_inside("dist")

        self.assertTrue(result.exists())
        self.assertIn(result.name, {child.name for child in output.iterdir()})

    def test_build_output_survives_cleanup(self):
        output, result = self._build_inside("build")

        self.assertTrue(result.exists())
        self.assertIn(result.name, {child.name for child in output.iterdir()})

    def test_output_below_dist_survives_cleanup(self):
        output, result = self._build_inside(Path("dist") / "releases")

        self.assertTrue(result.exists())
        self.assertTrue(output.is_dir())
        self.assertIn(result.name, {child.name for child in output.iterdir()})

    def _assert_output_not_packaged(self, relative_output):
        project = self._project()
        output = project / relative_output
        compiler = FlangCompiler(
            project, output_path=output, sandbox=False, compiler_name="zipapp"
        )

        result = compiler.run()

        self.assertIsNotNone(result, compiler.last_error)
        paths = [entry.get("path") for entry in read_iflapp_header(result).manifest]
        prefix = relative_output.as_posix() + "/"
        self.assertFalse(
            [path for path in paths if path and path.startswith(prefix)],
            "la carpeta de salida se copió dentro del paquete",
        )
        self.assertLess(len(paths), 100, "el paquete contiene una copia de sí mismo")

    def test_output_folder_is_not_packaged_inside_itself(self):
        self._assert_output_not_packaged(Path("releases"))

    def test_nested_output_folder_is_not_packaged(self):
        self._assert_output_not_packaged(Path("artifacts") / "releases")


if __name__ == "__main__":
    unittest.main()
