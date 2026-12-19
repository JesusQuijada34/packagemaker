# -*- coding: utf-8 -*-
"""La carpeta de salida del build no puede ser la del proyecto (R-1c7e4a92).

El nombre del paquete y el del proyecto comparten formato canónico, así que
compilar con la salida en la carpeta que contiene el proyecto apuntaba al
mismo directorio: ``_copy_package_files()`` borraba cada subcarpeta antes de
copiarla sobre sí misma, ``remove_tree(package_path)`` borraba el proyecto
cuando faltaba un binario y ``_cleanup_package_folder()`` lo borraba al
terminar. En Windows, los archivos bloqueados durante ese borrado aparecían
como ``WIN32: ACCESO DENEGADO`` (issue #133).
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from lib.blindcubeEngine.BuildThread import FlangCompiler
from lib.makeselfEngine.template_engine import create_project_from_templates
from lib.projectNameFormatter import ProjectNameFormatter


class OutputFolderIsNotTheProjectTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _project(self, platform="Knosthalij"):
        name = ProjectNameFormatter.format_project_folder(
            "Influent", "demo", "1.0", platform
        )
        project = self.root / name
        create_project_from_templates(
            project,
            publisher="Influent",
            app_id="demo",
            name="Demo",
            author="JesusQuijada34",
            platform=platform,
            version_base="1.0",
        )
        return project

    def _compiler(self, project, output):
        compiler = FlangCompiler(project, output_path=output, sandbox=False)
        self.assertTrue(compiler.parse_details_xml())
        self.assertTrue(compiler.find_scripts())
        return compiler

    def test_create_package_refuses_an_output_that_is_the_project(self):
        """Salida = carpeta que contiene el proyecto: se rechaza y no se toca."""
        project = self._project()
        compiler = self._compiler(project, self.root)

        self.assertFalse(compiler.create_package("Windows"))

        self.assertTrue(compiler.last_error)
        self.assertTrue(project.is_dir(), "el proyecto no puede desaparecer")
        for marker in ("details.xml", "updater.py", "autorun"):
            self.assertTrue((project / marker).is_file(), f"falta {marker}")
        self.assertTrue((project / "app").is_dir(), "falta app/")
        self.assertTrue((project / "config" / "settings.json").is_file())

    def test_create_package_refuses_the_project_as_output_folder(self):
        """Salida = el propio proyecto, aunque el sufijo de plataforma cambie."""
        project = self._project("AlphaCube")
        compiler = self._compiler(project, project)

        self.assertFalse(compiler.create_package("Linux"))
        self.assertTrue(project.is_dir())
        self.assertTrue((project / "details.xml").is_file())

    def test_cleanup_never_removes_the_project_folder(self):
        project = self._project()
        compiler = self._compiler(project, self.root)
        iflapp = self.root / "demo.iflapp"
        iflapp.write_bytes(b"PK\x03\x04")

        compiler._cleanup_package_folder(project, iflapp)

        self.assertTrue(project.is_dir())
        self.assertTrue((project / "details.xml").is_file())

    def test_cleanup_still_removes_a_temporary_package_folder(self):
        project = self._project()
        compiler = self._compiler(project, self.root)
        package = self.root / "releases" / "paquete"
        package.mkdir(parents=True)
        (package / "details.xml").write_text("<details/>", encoding="utf-8")
        iflapp = self.root / "demo.iflapp"
        iflapp.write_bytes(b"PK\x03\x04")

        compiler._cleanup_package_folder(package, iflapp)

        self.assertFalse(package.exists())

    def test_package_is_still_built_outside_the_project(self):
        project = self._project("Danenone")
        (project / "dist").mkdir(exist_ok=True)
        (project / "dist" / "demo").write_bytes(b"binario")
        output = self.root / "releases"
        compiler = self._compiler(project, output)

        self.assertTrue(compiler.create_package("Linux"))
        package = output / ProjectNameFormatter.format_package_folder(
            compiler.metadata["publisher"],
            compiler.metadata["app"],
            compiler.metadata["version"],
            "Danenone",
        )
        self.assertTrue(package.is_dir())
        self.assertNotEqual(package.resolve(), project.resolve())
        self.assertTrue((package / "demo").is_file())
        self.assertTrue((package / "details.xml").is_file())


if __name__ == "__main__":
    unittest.main()
