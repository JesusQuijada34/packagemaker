# -*- coding: utf-8 -*-
"""El build no debe escribir artefactos en el proyecto del usuario.

Issue #133: en Linux, ``_compile_binary`` convertía ``app/app-icon.ico`` a
``app/app-icon.png`` **dentro del proyecto**, así que un build dejaba un archivo
nuevo en la fuente y, si el usuario ya tenía su propio PNG, lo sustituía por una
miniatura de 64 px. El PNG que necesita el paquete Linux debe generarse sobre la
copia empaquetada, no sobre el proyecto.
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import pytest

from lib.blindcubeEngine.BuildThread import FlangCompiler

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ICON = ROOT / "app" / "app-icon.ico"
LINUX_ONLY = unittest.skipUnless(
    sys.platform.startswith("linux"),
    "la conversión ICO→PNG del build sólo ocurre en Linux",
)


def _make_project(root: Path) -> Path:
    project = root / "project"
    (project / "app").mkdir(parents=True)
    (project / "details.xml").write_text(
        "<app><publisher>Influent</publisher><app>portableapp</app>"
        "<version>v1.0</version><platform>AlphaCube</platform></app>",
        encoding="utf-8",
    )
    (project / "portableapp.py").write_text("print('portable')\n", encoding="utf-8")
    shutil.copy(SOURCE_ICON, project / "app" / "app-icon.ico")
    return project


def _custom_png(path: Path) -> bytes:
    """PNG real y distinto del de la plantilla, para detectar sobrescrituras."""
    Image = pytest.importorskip("PIL.Image")
    Image.new("RGBA", (128, 128), (10, 200, 90, 255)).save(path, format="PNG")
    return path.read_bytes()


def _build_and_package(project: Path, output: Path):
    compiler = FlangCompiler(project, output, compiler_name="zipapp", sandbox=False)
    assert compiler.parse_details_xml()
    assert compiler.find_scripts()
    assert compiler.compile_binaries("Linux"), compiler.last_error
    assert compiler.create_package("Linux"), compiler.last_error
    return next(path for path in output.iterdir() if path.is_dir())


class BuildIconArtifactTests(unittest.TestCase):
    @LINUX_ONLY
    def test_build_does_not_write_a_png_into_the_project(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = _make_project(root)

            package_dir = _build_and_package(project, root / "output")

            self.assertFalse(
                (project / "app" / "app-icon.png").exists(),
                "el build no debe inyectar app-icon.png en el proyecto",
            )
            self.assertTrue((package_dir / "app" / "app-icon.ico").is_file())
            self.assertTrue(
                (package_dir / "app" / "app-icon.png").is_file(),
                "el paquete Linux sí necesita el PNG para el lanzador",
            )

    @LINUX_ONLY
    def test_build_preserves_the_users_own_png(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = _make_project(root)
            custom = _custom_png(root / "usuario.png")
            (project / "app" / "app-icon.png").write_bytes(custom)

            package_dir = _build_and_package(project, root / "output")

            self.assertEqual((project / "app" / "app-icon.png").read_bytes(), custom)
            self.assertEqual((package_dir / "app" / "app-icon.png").read_bytes(), custom)

    @LINUX_ONLY
    def test_build_regenerates_a_png_that_is_not_a_png(self):
        """Un ``.png`` con bytes que no son de PNG no se puede pintar (R-9c2f4a18)."""
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = _make_project(root)
            (project / "app" / "app-icon.png").write_bytes(b"png-del-usuario")

            package_dir = _build_and_package(project, root / "output")

            packaged = (package_dir / "app" / "app-icon.png").read_bytes()
            self.assertTrue(packaged.startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main()
