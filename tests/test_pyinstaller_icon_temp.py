# -*- coding: utf-8 -*-
"""El backend PyInstaller no debe escribir el icono dentro del proyecto.

Issue #133: ``EmbeddedPyInstaller.compile_to_exe()`` convertía el ``.ico`` a
``.png`` junto al original en Linux, así que compilar desde el IDE dejaba
``app/app-icon.png`` en la fuente del usuario. La conversión debe vivir en el
directorio de compilación, que se borra al terminar.
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lib.flatcubeEngine.pyinstaller_embedded import EmbeddedPyInstaller

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ICON = ROOT / "app" / "app-icon.ico"
LINUX_ONLY = unittest.skipUnless(
    sys.platform.startswith("linux"),
    "la conversión ICO→PNG del backend sólo ocurre en Linux",
)


def _project(root: Path) -> Path:
    project = root / "project"
    (project / "app").mkdir(parents=True)
    (project / "demo.py").write_text("print('demo')\n", encoding="utf-8")
    shutil.copy(SOURCE_ICON, project / "app" / "app-icon.ico")
    return project


class LinuxIconPathTests(unittest.TestCase):
    @LINUX_ONLY
    def test_icon_is_converted_inside_the_build_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = _project(root)
            build_dir = root / "build"
            build_dir.mkdir()
            icon = project / "app" / "app-icon.ico"

            result = Path(EmbeddedPyInstaller._linux_icon(str(icon), str(build_dir)))

            self.assertEqual(result, build_dir / "pm-icon" / "app-icon.png")
            self.assertTrue(result.is_file())
            self.assertFalse((project / "app" / "app-icon.png").exists())

    @LINUX_ONLY
    def test_a_png_icon_is_used_as_is(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = _project(root)
            png = project / "app" / "app-icon.png"
            png.write_bytes(b"png")

            result = EmbeddedPyInstaller._linux_icon(str(png), str(root / "build"))

            self.assertEqual(result, str(png))

    @LINUX_ONLY
    def test_a_failed_conversion_keeps_the_original_icon(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = _project(root)
            icon = project / "app" / "app-icon.ico"

            with mock.patch(
                "lib.linux_icon_handler.convert_ico_to_png", return_value=False
            ):
                result = EmbeddedPyInstaller._linux_icon(str(icon), str(root / "build"))

            self.assertEqual(result, str(icon))
            self.assertFalse((project / "app" / "app-icon.png").exists())

    @LINUX_ONLY
    def test_compile_passes_an_icon_outside_the_project(self):
        """Con PyInstaller aislado, el ``--icon`` no apunta a la fuente."""
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = _project(root)
            seen = {}

            def fake_run():
                seen["argv"] = list(sys.argv)

            with mock.patch(
                "PyInstaller.__main__.run", side_effect=fake_run
            ):
                pyi = EmbeddedPyInstaller()
                try:
                    pyi.compile_to_exe(
                        script_path=str(project / "demo.py"),
                        output_name="demo",
                        output_dir=str(root / "out"),
                        icon_path=str(project / "app" / "app-icon.ico"),
                        windowed=False,
                        cwd=str(project),
                    )
                    icon_arg = Path(seen["argv"][seen["argv"].index("--icon") + 1])
                    self.assertNotIn(project, icon_arg.parents)
                    self.assertTrue(icon_arg.is_file())
                    self.assertFalse((project / "app" / "app-icon.png").exists())
                finally:
                    pyi.cleanup()


if __name__ == "__main__":
    unittest.main()
